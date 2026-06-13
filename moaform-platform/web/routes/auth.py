# routes/auth.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db, execute_sql, execute_commit_sql
import hashlib
# auth라는 이름의 블루프린트 생성
auth_bp = Blueprint('auth', __name__)

# 로그인 페이지
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        input_hash = hashlib.md5(password.encode()).hexdigest()

        #fetch_one=True 하나의 정보만 조회가 된다.
        user = execute_sql(f"SELECT * FROM users WHERE email = '{email}' AND password_hash = '{input_hash}'", fetch_one=True)
        
        if user:
            # 파이썬 딕셔너리는 user.status가 아니라 user.get('status')로 꺼내야 합니다.
            if user['status'] == 'BANNED':
                flash("관리자에 의해 정지된 계정입니다. 로그인이 제한됩니다.")
                return redirect(url_for('auth.login'))
            else:
                session['user_id'] = user['id']
                session['name'] = user['name']
                session['role'] = user['role']

                flash(f"{session['name']}님 환영합니다!") # 성공 시 한 번만 flash
                return redirect(url_for('index'))
        else:
            flash("이메일이나 비밀번호가 틀렸습니다.") # 실패 시 flash
            return redirect(url_for('auth.login')) # 로그인 페이지로 다시 이동
        
    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    # [GET] 회원가입 페이지 보여주기
    if request.method == 'GET':
        return render_template('register.html')

    # [POST] 회원가입 데이터 DB에 저장하기
    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')
    hashed_password = hashlib.md5(password.encode()).hexdigest()


    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    try:
        #  이메일 중복 확인 (같은 이메일이 있는지 검사)
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash("이미 사용 중인 이메일입니다.")
            return redirect(url_for('auth.register'))

        # 신규 사용자 DB 등록
        sql = "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)"
        cursor.execute(sql, (name, email,hashed_password))
        conn.commit()

        flash("회원가입이 완료되었습니다! 이제 로그인해 주세요.")
        return redirect(url_for('auth.login'))

    except Exception as e:
        conn.rollback()
        print(f"Register Error: {e}")
        flash("회원가입 처리 중 오류가 발생했습니다.")
        return redirect(url_for('auth.register'))
    finally:
        cursor.close()
        conn.close()

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))