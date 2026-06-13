from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db, execute_sql, execute_commit_sql
from utils import login_required
import math

from datetime import datetime
survey_private_bp = Blueprint('survey_private', __name__)

@survey_private_bp.route('/invitedsurveys', methods=['GET'])
@login_required
def invited_surveys():
    # URL 파라미터 수신
    uid = request.args.get('user')
    page = request.args.get('page', 1, type=int)
    per_page = 5 # 5개씩 출력
    
    if uid is None:
        return "잘못된 접근입니다.", 400

    # 전체 초대받은 설문 개수 조회 ( fetch_one=True)
    count_sql = f"SELECT COUNT(*) as total FROM survey_invitations WHERE user_id = {uid}"
    count_result = execute_sql(count_sql, fetch_one=True)
    
    # 에러 방지용 안전장치
    total_count = count_result['total'] if count_result else 0
    total_pages = math.ceil(total_count / per_page)
    if total_pages == 0:
        total_pages = 1

    # OFFSET 계산
    offset = (page - 1) * per_page

    # 메인 데이터 조회 
    sql = f"""
        SELECT 
            s.id,
            s.title,
            u.name AS creator_name,
            si.invited_at,
            IF(r.id IS NOT NULL, '응답 완료', '미응답') AS response_status
        FROM survey_invitations si
        JOIN surveys s ON si.survey_id = s.id
        JOIN users u ON s.creator_id = u.id
        LEFT JOIN responses r ON si.survey_id = r.survey_id AND si.user_id = r.respondent_id
        WHERE si.user_id = {uid}
        ORDER BY si.invited_at DESC
        LIMIT {per_page} OFFSET {offset}
    """
    
    invitedsurveys = execute_sql(sql)
    
    # 에러로 인한 화면 깨짐 방지
    if invitedsurveys is None:
        invitedsurveys = []
        
    # 템플릿으로 변수들 전달
    return render_template('invited-surveys.html', 
                           surveys=invitedsurveys,
                           current_page=page,
                           total_pages=total_pages,
                           uid=uid)

@survey_private_bp.route('/surveyinvites', methods=['GET', 'POST'])
@login_required
def surveyinvites():
    sid = request.args.get('id') if request.method == 'GET' else request.form.get('survey_id')
    user_id = session.get('user_id')

    if not sid:
        return "id 파라미터가 필요합니다.", 400

    # [POST] 초대장 발송 처리
    if request.method == 'POST':
        email = request.form.get('email')
        if not email:
            return "초대할 이메일 주소가 필요합니다.", 400

   
        target_user = execute_sql(f"SELECT id FROM users WHERE email = '{email}'", fetch_one=True)
        if not target_user:
            flash("존재하지 않는 회원 이메일입니다.")
            return redirect(url_for('survey_private.surveyinvites', id=sid))
        
        target_user_id = target_user['id']

        # 이미 초대되었는지 확인
        already = execute_sql(f"SELECT 1 FROM survey_invitations WHERE survey_id = {sid} AND user_id = {target_user_id} LIMIT 1", fetch_one=True)
        if already:
            flash("이미 초대된 사용자입니다.")
            return redirect(url_for('survey_private.surveyinvites', id=sid))

        # 초대 추가 (데이터 변경이므로 commit 함수 사용)
        success = execute_commit_sql(f"INSERT INTO survey_invitations (survey_id, user_id) VALUES ({sid}, {target_user_id})")
        if success:
            flash(f"{email} 사용자를 성공적으로 초대했습니다.")
        else:
            flash("초대 처리 중 오류가 발생했습니다.")
            
        return redirect(url_for('survey_private.surveyinvites', id=sid))

    # [GET] 초대 관리 페이지 조회
    #  설문 정보 조회
    survey = execute_sql(f"SELECT * FROM surveys WHERE id = {sid}", fetch_one=True)
    if not survey:
        return "존재하지 않는 설문조사입니다.", 404

    # 초대 목록 조회
    invites_sql = f"""
        SELECT 
            u.id AS target_user_id,  
            u.email,
            CASE 
                WHEN r.id IS NOT NULL THEN '응답 완료'
                ELSE '미응답'
            END AS status
        FROM survey_invitations si
        JOIN users u ON si.user_id = u.id
        LEFT JOIN responses r ON si.survey_id = r.survey_id AND si.user_id = r.respondent_id
        WHERE si.survey_id = {sid}
        ORDER BY u.email ASC
    """
    invites = execute_sql(invites_sql) or []

    return render_template('survey-invites.html', survey=survey, invites=invites)

@survey_private_bp.route('/survey-invite-delete', methods=['GET'])
@login_required
def survey_invite_delete():
    # GET 파라미터에서 ID들을 가져옵니다.
    survey_id = request.args.get('survey_id')
    user_id = request.args.get('user_id')
    
    if not survey_id or not user_id:
        return "설문 ID와 사용자 ID가 필요합니다.", 400

    delete_sql = f"DELETE FROM survey_invitations WHERE survey_id = {survey_id} AND user_id = {user_id}"
    
    # 공통 함수 적용
    success = execute_commit_sql(delete_sql)
    
    if success:
        flash("초대가 취소되었습니다.")
    else:
        flash("초대 취소 중 오류가 발생했습니다.")
        
    return redirect(url_for('survey_private.surveyinvites', id=survey_id))