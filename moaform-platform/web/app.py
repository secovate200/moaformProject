from flask import Flask, render_template, request, session, redirect, url_for, flash
import mysql.connector
import os
import math
app = Flask(__name__)
app.secret_key = 'moaform_secret_key'
from routes.auth import auth_bp
from db import execute_sql, execute_commit_sql
from utils import login_required
from routes.surveys import survey_bp
from routes.surveys_private import survey_private_bp
from routes.profile import profile_bp
from routes.admin import admin_bp

app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(admin_bp, url_prefix='/admin')
app.register_blueprint(survey_bp, url_prefix='/survey')
app.register_blueprint(survey_private_bp, url_prefix='/private')
app.register_blueprint(profile_bp, url_prefix='/profile')

#  라우팅 기본페이지
@app.route('/')
@login_required
def index():
    sort_by = request.args.get('sort', 'newest')
    search_query = request.args.get('search', '').strip()
    
    # 현재 페이지 번호 (기본값 1)와 페이지당 개수(9개)
    page = request.args.get('page', 1, type=int)
    per_page = 9
    
    #  검색어 조건 (search_clause) 분리
    search_clause = ""
    if search_query:
        search_clause = f" AND (s.title LIKE '%{search_query}%' OR u.name LIKE '%{search_query}%') "

    # 전체 설문 개수 조회 및 총 페이지 수 계산
    count_query = f"""
        SELECT COUNT(*) as total
        FROM surveys s
        JOIN users u ON s.creator_id = u.id
        WHERE s.visibility = 'PUBLIC' and s.status ='ACTIVE'
        {search_clause}
    """
    
    # 공통 함수 적용: 하나만 가져오므로 fetch_one=True
    count_result = execute_sql(count_query, fetch_one=True) #페이지네이션 기법을 적용하기 위해 
    total_count = count_result['total'] if count_result else 0
    
    total_pages = math.ceil(total_count / per_page) # 총 페이지 수 계산 (올림)
    if total_pages == 0: 
        total_pages = 1

    # 정렬 기준 (order_clause)
    if sort_by == 'deadline':
        order_clause = "ORDER BY s.end_date ASC"
    else:
        order_clause = "ORDER BY s.created_at DESC"

    # 데이터 자르기 (LIMIT & OFFSET)
    offset = (page - 1) * per_page
    limit_clause = f"LIMIT {per_page} OFFSET {offset}"

    # 최종 쿼리 실행 (검색 +정렬 + 페이지네이션 모두결합)
    query = f"""
        SELECT 
            s.*, 
            u.name AS creator_name 
        FROM surveys s
        JOIN users u ON s.creator_id = u.id
        WHERE s.visibility = 'PUBLIC' and s.status ='ACTIVE'
        {search_clause}
        {order_clause}
        {limit_clause}
    """
    
    
    surveys = execute_sql(query)
    
    # 에러로 인해 None이 반환될경우 HTML에서 에러가 나지 않도록 빈 리스트 처리
    if surveys is None:
        surveys = []
    
    return render_template('index.html', 
                           name=session.get('name'), 
                           surveys=surveys, 
                           current_sort=sort_by, 
                           current_search=search_query,
                           current_page=page,
                           total_pages=total_pages)


    uid = request.args.get('user')
    
    # uid가 없을 때 서버가 멈추는 것을 방지
    if uid is None:
        return "user 파라미터를 입력해주세요.", 400

    sql = f"SELECT * FROM users WHERE id = {uid}"
    #  공통 함수 적용 (한 명의 정보만 가져오므로 fetch_one=True)
    user = execute_sql(sql, fetch_one=True)
    # 에러가 나거나 없는 유저일 경우 화면 깨짐 방지
    if user is None:
        user = {}
    return render_template('profile.html', user=user)



@app.after_request
def apply_utf8_charset(response):
    # 응답이 HTML 문서일 때만 인코딩을 적용 
    if response.mimetype == 'text/html':
        response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80, debug=True)