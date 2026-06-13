import mysql.connector
import os
# 1. DB 설정 (utf8mb4 강제)
def get_db():
    conn = mysql.connector.connect(
        host=os.environ.get('DB_HOST', 'moaform-db'),
        user=os.environ.get('DB_USER', 'root'),          # 환경 변수에서 가져오기
        password=os.environ.get('DB_PASSWORD', 'password'), # 환경 변수에서 가져오기
        database=os.environ.get('DB_NAME', 'moaform_db'),   # 환경 변수에서 가져오기
        charset='utf8mb4',
        use_unicode=True,
        use_pure=True
    )
    cursor = conn.cursor()
    cursor.execute("SET NAMES utf8mb4")
    cursor.close()
    return conn

#
#  SQL실행 함수 (공통적인 부분은 한번에 처리하여 가독성 향상의 목적)
#
def execute_sql(sql, fetch_one=False):
    conn = get_db() #db를 설정하여 인코딩 방식을 지정
    cursor = conn.cursor(dictionary=True) # 사전형태로 받음
    try:
        cursor.execute(sql)# sql구문을 실행
        if fetch_one:#한개의 데이터인지 여부를 파악
            return cursor.fetchone()# 실행후 한개의 데이터만 반환
        return cursor.fetchall()# 여러개의 데이터 반환(fetch_one이 Flase인경우 실행)
    except Exception as e:
        print(f"SQL Error: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

#  sql에서 데이터의 변형이 일어 난 경우 db에 저장을 명령하는 commit가 있다 . select 같은 경우는 변영이 없지만 Insert Update Delete는 변경이 있기에 commit작업이 필요하다.
def execute_commit_sql(sql):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(sql)
        conn.commit()  # 핵심! 변경사항을 DB에 완전히 저장합니다.
        return True
    except Exception as e:
        print(f"SQL Commit Error: {e}")
        conn.rollback() # 에러가 나면 변경사항을 취소(롤백)합니다.
        return False
    finally:
        cursor.close()
        conn.close()
