from functools import wraps
from flask import Flask, render_template, request, session, redirect, url_for, flash
# 2. 데코레이터: 이 데코레이터는  세션을 검사하여 로그인 여부를 파악 하고 로그인이 안되어 있는 경우 login페이지로 리다이렉트한다.
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function
