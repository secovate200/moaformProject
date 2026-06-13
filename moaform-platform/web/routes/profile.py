# routes/profile.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db, execute_sql, execute_commit_sql
from utils import login_required

# profile　이라는 이름의 블루프린트 생성
profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/profile', methods=['GET'])
def profile():
    uid = request.args.get('user')
    
    # uid가 없을 때 서버가 멈추는 것을 방지
    if uid is None:
        return "user 파라미터를 입력해주세요.", 400
    
    sql = f"SELECT * FROM users WHERE id = {uid}"
    # 공통 함수 적용 (한 명의 정보만 가져오므로 fetch_one=True)
    user = execute_sql(sql, fetch_one=True)
    # 에러가 나거나 없는 유저일 경우 화면 깨짐 방지
    if user is None:
        user = {}
    return render_template('profile.html', user=user)

@profile_bp.route('/profile/edit', methods=['POST'])
@login_required
def profile_edit():
    user_id = session.get('user_id')
    name = request.form.get('name')
    password = request.form.get('password')

    # 상황에 맞는 쿼리문 생성
    if password and len(password) > 0:
  
      
        sql = f"UPDATE users SET name = '{name}', password_hash = '{password}' WHERE id = {user_id}"
    else:
        sql = f"UPDATE users SET name = '{name}' WHERE id = {user_id}"
    
    # 공통 함수 적용
    success = execute_commit_sql(sql)
    
    if success:
        session['name'] = name # 세션 동기화
        flash("정보가 성공적으로 수정되었습니다.")
    else:
        flash("정보 수정에 실패했습니다.")
        
    return redirect(url_for('profile.profile', user=user_id))

@profile_bp.route('/profile/delete', methods=['POST'])
@login_required
def profile_delete():
    user_id = session.get('user_id')
    
    # 공통 함수로 삭제 처리
    success = execute_commit_sql(f"DELETE FROM users WHERE id = {user_id}")
    
    if success:
        # 세션 초기화 (로그아웃 처리)
        session.clear()
        flash("회원 탈퇴가 완료되었습니다.")
        return redirect(url_for('auth.login'))
    else:
        # 실패 시 복귀
        flash("탈퇴 처리 중 오류가 발생했습니다.")
        return redirect(url_for('profile.profile', user=user_id))
