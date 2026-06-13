from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db, execute_sql, execute_commit_sql
from utils import login_required
import math

from datetime import datetime
survey_bp = Blueprint('survey', __name__)

@survey_bp.route('/mysurveys', methods=['GET'])
@login_required
def my_surveys():
    uid = request.args.get('user')
    page = request.args.get('page', 1, type=int)
    per_page = 5 
    
    if uid is None:
        return "user 파라미터를 입력해주세요.", 400

    # 사용자가 만든 전체 설문 개수 조회 (단일 결과이므로 fetch_one=True)
    count_sql = f"SELECT COUNT(*) as total FROM surveys WHERE creator_id = {uid}"
    count_result = execute_sql(count_sql, fetch_one=True)
    
    # 에러 방지용 안전장치
    total_count = count_result['total'] if count_result else 0
    total_pages = math.ceil(total_count / per_page)
    if total_pages == 0: 
        total_pages = 1

    # 데이터 자르기용 OFFSET 계산
    offset = (page - 1) * per_page
    
    # 실제 데이터 조회 (목록이므로 fetchall 기본값 적용)
    sql = f"SELECT * FROM surveys WHERE creator_id = {uid} ORDER BY created_at DESC LIMIT {per_page} OFFSET {offset}"
    surveys = execute_sql(sql)
    
    # 에러 시 빈 리스트로 처리하여 화면 렌더링 에러 방지
    if surveys is None:
        surveys = []
    
    return render_template('my-surveys.html', 
                           surveys=surveys, 
                           current_page=page, 
                           total_pages=total_pages,
                           uid=uid)


@survey_bp.route('/survey', methods=['GET', 'POST'])
@login_required
def survey():
    user_id = session.get('user_id')
    sid = request.args.get('sid') or request.form.get('survey_id')

    if not sid:
        return "sid 파라미터가 필요합니다.", 400

    # 설문 마스터 정보 조회
    survey = execute_sql(f"SELECT * FROM surveys WHERE id = {sid}", fetch_one=True)
    if not survey:
        return "존재하지 않는 설문입니다.", 404

    # [마감 처리]
    if survey['status'] == 'ACTIVE' and survey['end_date'] < datetime.now():
        execute_commit_sql(f"UPDATE surveys SET status = 'CLOSED' WHERE id = {sid}")
        survey['status'] = 'CLOSED'

    if survey['status'] == 'CLOSED':
        flash("마감된 설문조사입니다.")
        return redirect(url_for('index'))

    # 중복 참여 체크
    already_responded = execute_sql(f"SELECT id FROM responses WHERE survey_id = {sid} AND respondent_id = {user_id}", fetch_one=True)
    if already_responded:
        flash("이미 참여한 설문조사입니다.")
        return redirect(url_for('index'))

    # [GET] 화면 표시
    if request.method == 'GET':
        questions = execute_sql(f"SELECT * FROM questions WHERE survey_id = {sid} ORDER BY order_num ASC")
        for q in questions:
            if q['question_type'] == 'MULTIPLE_CHOICE':
                q['options'] = execute_sql(f"SELECT * FROM question_options WHERE question_id = {q['id']} ORDER BY order_num ASC")
            else:
                q['options'] = []
        return render_template('survey-detail.html', survey=survey, questions=questions)

    # [POST] 설문 제출 
    elif request.method == 'POST':

        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO responses (survey_id, respondent_id) VALUES (%s, %s)", (sid, user_id))
            response_id = cursor.lastrowid 

            for key, value in request.form.items():
                if key.startswith('q_'):
                    question_id = key.split('_')[1]
                    q = execute_sql(f"SELECT question_type FROM questions WHERE id = {question_id}", fetch_one=True)
                    
                    if q['question_type'] == 'MULTIPLE_CHOICE':
                        cursor.execute("INSERT INTO response_answers (response_id, question_id, selected_option_id) VALUES (%s, %s, %s)", (response_id, question_id, value))
                    else:
                        cursor.execute("INSERT INTO response_answers (response_id, question_id, short_answer_text) VALUES (%s, %s, %s)", (response_id, question_id, value))
            
            conn.commit()
            flash("설문 참여가 완료되었습니다!")
        except Exception as e:
            conn.rollback()
            return f"Database Error: {e}", 500
        finally:
            cursor.close()
            conn.close()
        return redirect(url_for('index'))

@survey_bp.route('/survey/create', methods=['GET', 'POST'])
@login_required
def survey_create():
    if request.method == 'GET':
        return render_template('survey-create.html')

    # POST 요청: 트랜잭션 시작
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        title = request.form.get('title')
        description = request.form.get('description', '')
        visibility = request.form.get('is_public', 'PUBLIC').upper()
        end_date = request.form.get('end_date')
        user_id = session.get('user_id')

        if not title or not end_date:
            return "제목과 마감 일시는 필수 입력 항목입니다.", 400

        #  설문 마스터 저장
        cursor.execute("""
            INSERT INTO surveys (title, description, visibility, creator_id, end_date) 
            VALUES (%s, %s, %s, %s, %s)
        """, (title, description, visibility, user_id, end_date))
        survey_id = cursor.lastrowid

        # 질문 저장
        q_texts = request.form.getlist('q_text[]')
        q_types = request.form.getlist('q_type[]')

        for i, (q_text, q_type) in enumerate(zip(q_texts, q_types)):
            cursor.execute("""
                INSERT INTO questions (survey_id, question_text, question_type, order_num) 
                VALUES (%s, %s, %s, %s)
            """, (survey_id, q_text, q_type, i + 1))
            question_id = cursor.lastrowid

            #  객관식 옵션 저장
            if q_type == 'MULTIPLE_CHOICE':
                options = request.form.getlist(f'q_{i+1}_opts[]')
                for idx, opt_text in enumerate(options):
                    cursor.execute("""
                        INSERT INTO question_options (question_id, option_text, order_num) 
                        VALUES (%s, %s, %s)
                    """, (question_id, opt_text, idx + 1))

        conn.commit() # 모든 과정이 성공하면 한 번에 반영
        flash("설문지가 성공적으로 생성되었습니다!")
        return redirect(url_for('index'))

    except Exception as e:
        conn.rollback() # 하나라도 실패하면 전체 취소
        print(f"DEBUG ERROR: {e}")
        return f"Database Error: {e}", 500
    finally:
        cursor.close()
        conn.close()


@survey_bp.route('/surveyresult', methods=['GET'])
@login_required
def surveyresult():
    sid = request.args.get('id')
    if not sid:
        return "id 파라미터가 필요합니다.", 400

    #  설문 마스터 정보 조회
    survey_data = execute_sql(f"SELECT * FROM surveys WHERE id = {sid}", fetch_one=True)
    if not survey_data:
        return "존재하지 않는 설문조사입니다.", 404
        
    # 총 참여자 수 집계
    total_res = execute_sql(f"SELECT COUNT(id) AS total FROM responses WHERE survey_id = {sid}", fetch_one=True)
    total_responses = total_res['total'] if total_res else 0

    #  질문 목록 조회
    questions = execute_sql(f"SELECT * FROM questions WHERE survey_id = {sid} ORDER BY order_num ASC")
    
    if questions:
        per_page = 3 # 한 페이지당 답변 수
        for q in questions:
            q_id = q['id']

            if q['question_type'] == 'MULTIPLE_CHOICE':
                opt_sql = f"""
                    SELECT o.id, o.option_text, COUNT(ra.id) AS selection_count
                    FROM question_options o
                    LEFT JOIN response_answers ra ON o.id = ra.selected_option_id
                    WHERE o.question_id = {q_id}
                    GROUP BY o.id, o.option_text, o.order_num
                    ORDER BY o.order_num ASC
                """
                q['options_result'] = execute_sql(opt_sql)

            elif q['question_type'] == 'SHORT_ANSWER':
                # 현재 질문의 페이지 정보 가져오기
                current_page = request.args.get(f'page_{q_id}', 1, type=int)
                
                # 전체 답변 수 조회
                count_sql = f"SELECT COUNT(*) as total FROM response_answers WHERE question_id = {q_id} AND short_answer_text IS NOT NULL"
                total_data = execute_sql(count_sql, fetch_one=True)
                total_answers = total_data['total'] if total_data else 0
                
                q['total_pages'] = (total_answers + per_page - 1) // per_page
                q['current_page'] = current_page
                
                # 해당 페이지 데이터조회 
                offset = (current_page - 1) * per_page
                ans_sql = f"""
                    SELECT short_answer_text 
                    FROM response_answers 
                    WHERE question_id = {q_id} AND short_answer_text IS NOT NULL
                    LIMIT {per_page} OFFSET {offset}
                """
                q['text_results'] = execute_sql(ans_sql)

    return render_template('survey-results.html', 
                           survey=survey_data, 
                           total=total_responses, 
                           questions=questions)

@survey_bp.route('/survayclose', methods=['GET'])
@login_required
def survey_close():
    sid = request.args.get('id')
    # 유저 정보를 다시 돌려주기 위해 세션에서 가져옵니다.
    user_id = session.get('user_id') 

    if not sid:
        return "id 파라미터가 필요합니다.", 400

  
    sql = f"UPDATE surveys SET status = 'CLOSED' WHERE id = {sid}"
    
    #  공통 함수적용
    success = execute_commit_sql(sql)
    
    if success:
        flash("마감 처리되었습니다.")
    else:
        flash("마감 처리 중 오류가 발생했습니다.")
        
    #  리다이렉트 처리 (referrer가 있으면 거기로, 없으면 마이페이지로)
    if request.referrer:
        return redirect(request.referrer)
    else:
        return redirect(url_for('my_surveys', user=user_id))
