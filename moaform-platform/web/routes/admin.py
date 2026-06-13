# routes/admin.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import execute_sql, execute_commit_sql
from utils import login_required 
import math 
admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/adminsurveys', methods=['GET'])
@login_required
def admin_surveys():
    search_query = request.args.get('search', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 9 # 9개씩 출력
    
    # 검색어 조건 작성 
    where_clause = ""
    if search_query:
        where_clause = f" WHERE s.title LIKE '%{search_query}%' OR u.email LIKE '%{search_query}%'"
        
    # 전체 데이터 개수 조회 및 총 페이지 수 계산 (fetch_one=True 적용)
    count_sql = f"SELECT COUNT(*) as total FROM surveys s JOIN users u ON s.creator_id = u.id {where_clause}"
    count_result = execute_sql(count_sql, fetch_one=True)
    
    # 에러 방지용 안전장치 
    total_count = count_result['total'] if count_result else 0
    total_pages = math.ceil(total_count / per_page)
    if total_pages == 0:
        total_pages = 1

    #  LIMIT 및 OFFSET 계산
    offset = (page - 1) * per_page
    
    # 메인 데이터 조회 
    sql = f"""
        SELECT s.*, u.name AS creator_name, u.email AS creator_email 
        FROM surveys s
        JOIN users u ON s.creator_id = u.id
        {where_clause}
        ORDER BY s.created_at DESC
        LIMIT {per_page} OFFSET {offset}
    """
    
    surveys = execute_sql(sql)
    
    # 에러로 인한 화면 깨짐 방지
    if surveys is None:
        surveys = []

    return render_template('admin-surveys.html', 
                           surveys=surveys, 
                           search_query=search_query,
                           current_page=page,
                           total_pages=total_pages)

#  설문 강제 종료 처리 라우트 
@admin_bp.route('/admin/survey/close', methods=['POST'])
@login_required
def admin_survey_close():
    # 관리자 권한인지 한 번 더 체크 (보안 기본)
    if session.get('role') not in ['admin', 'ADMIN']:
        return "관리자 권한이 없습니다.", 403

    # HTML 폼(<input type="hidden" name="survey_id">)에서 값 수신
    survey_id = request.form.get('survey_id')
    
    if not survey_id:
        flash("잘못된 요청입니다.")
        return redirect(url_for('admin.admin_surveys'))

    # 상태를 'CLOSED'로 변경하는 취약한 쿼리 작성
    sql = f"UPDATE surveys SET status = 'CLOSED' WHERE id = {survey_id}"
    
    # 방금 만든 커밋 전용 함수로 실행
    success = execute_commit_sql(sql)
    
    if success:
        flash("설문이 강제로 종료되었습니다.")
    else:
        flash("설문 종료 처리 중 에러가 발생했습니다.")
        
    return redirect(url_for('admin.admin_surveys'))



@admin_bp.route('/adminusers', methods=['GET'])
@login_required
def admin_users():
    search_query = request.args.get('search', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 5

    
    where_clause = ""
    if search_query:
        where_clause = f" WHERE email LIKE '%{search_query}%' OR name LIKE '%{search_query}%'"

    # 전체 사용자 수 조회 (fetch_one=True)
    count_result = execute_sql(f"SELECT COUNT(*) as total FROM users {where_clause}", fetch_one=True)
    total_count = count_result['total'] if count_result else 0
    
    total_pages = math.ceil(total_count / per_page)
    if total_pages == 0:
        total_pages = 1

    # 데이터 조회 
    offset = (page - 1) * per_page
    sql = f"""
        SELECT * FROM users 
        {where_clause}
        ORDER BY created_at DESC
        LIMIT {per_page} OFFSET {offset}
    """
    
    users = execute_sql(sql) or []

    return render_template('admin-users.html', 
                           users=users, 
                           search_query=search_query,
                           current_page=page,
                           total_pages=total_pages)
# 사용자 강제 탈퇴 처리 라우트
# 사용자 상태 변경 (Ban / Unban 토글)
@admin_bp.route('/admin/user/toggle_ban', methods=['POST'])
@login_required
def admin_user_toggle_ban():
    target_user_id = request.form.get('user_id')
    current_user_id = session.get('user_id')
    new_status = request.form.get('new_status') # 'ACTIVE' 또는 'BANNED'
    
    if not target_user_id or not new_status:
        return "데이터가 누락되었습니다.", 400

    if str(target_user_id) == str(current_user_id):
        flash("자기 자신의 상태는 변경할 수 없습니다.")
        return redirect(request.referrer or url_for('admin.admin_users'))

    # 상태 업데이트 쿼리
    sql = f"UPDATE users SET status = '{new_status}' WHERE id = {target_user_id}"

    # 공통 함수 적용
    success = execute_commit_sql(sql)
    
    if success:
        msg = "계정이 정지되었습니다." if new_status == 'BANNED' else "계정 정지가 해제되었습니다."
        flash(msg)
    else:
        flash("상태 변경 중 오류가 발생했습니다.")
        
    return redirect(request.referrer or url_for('admin.admin_users'))

