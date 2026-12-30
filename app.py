import os, sqlite3, json, secrets
from pathlib import Path
from datetime import date
from flask import Flask, session, request, jsonify, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from model import predict

app = Flask(__name__)
base = Path(__file__).resolve().parent
DATABASE_URL = os.getenv('DATABASE_URL')
IS_PRODUCTION = bool(os.getenv('VERCEL'))
db = base / 'protrack.db'
secret_key = os.getenv('SECRET_KEY')
if IS_PRODUCTION and not secret_key:
    raise RuntimeError('Set SECRET_KEY in Vercel Project Environment Variables.')
app.config.update(
    SECRET_KEY=secret_key or 'local-development-key-change-me',
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=IS_PRODUCTION,
    MAX_CONTENT_LENGTH=2000000,
)

def connect():
    if DATABASE_URL:
        import psycopg
        return psycopg.connect(DATABASE_URL, sslmode='require')
    # Local development only. Vercel's function filesystem is not durable.
    return sqlite3.connect(db)

def init_db():
    with connect() as con:
        if DATABASE_URL:
            con.execute("""CREATE TABLE IF NOT EXISTS users(
                id BIGSERIAL PRIMARY KEY, name TEXT UNIQUE, password TEXT,
                admin BOOLEAN DEFAULT FALSE, rev INTEGER DEFAULT 0)""")
            con.execute("""CREATE TABLE IF NOT EXISTS records(
                owner BIGINT REFERENCES users(id) ON DELETE CASCADE,
                kind TEXT, ref TEXT, body TEXT, created_at TIMESTAMPTZ DEFAULT NOW(),
                PRIMARY KEY(owner,kind,ref))""")
        else:
            con.executescript("""
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, password TEXT, admin INTEGER DEFAULT 0, rev INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS records(owner INTEGER REFERENCES users(id),kind TEXT,ref TEXT,body TEXT, PRIMARY KEY(owner,kind,ref));
            """)

init_db()

def execute(con, sql, params=()):
    if DATABASE_URL:
        return con.execute(sql.replace('?', '%s'), params)
    return con.execute(sql, params)

def require(ok):
    if not ok: abort(400)

def habits(a):
    require(isinstance(a,list) and len(a)==4 and all(type(v) in (float,int) and 0<=v<=24 for v in a))
    require(a[3]<=a[0] and a[1]+max(a[0],a[2])<=24)

fields={'tasks':'title priority done steps','checks':'values mood','delays':'title reason',
        'focus':'title seconds','plans':'title done','scenarios':'title start values'}
def validate(kind,r):
    require(kind in fields and isinstance(r,dict) and set(r)==set(fields[kind].split()+['id','date']))
    import re
    require(isinstance(r['id'],str) and re.fullmatch('[0-9a-f-]{10,36}',r['id']))
    for k,v in r.items():
        if k in ('values','start'): habits(v)
        elif k=='done': require(type(v)==bool)
        elif k=='seconds': require(type(v)==int and 1<=v<=7200)
        elif k=='steps':
            require(isinstance(v,list) and len(v)<=50)
            for s in v:
                require(isinstance(s,list) and len(s)==2 and type(s[1])==bool and isinstance(s[0],str) and 0<len(s[0])<=150)
        else: require(isinstance(v,str) and 0<len(v.strip())<=150)
    try: date.fromisoformat(r['date'])
    except ValueError: abort(400)

@app.get('/')
def index():
    return send_from_directory(base/'templates','index.html')

@app.post('/api/<action>')
def api(action):
    data=request.get_json(silent=True)
    require(isinstance(data,dict))
    if action=='predict': require('start' in data and 'values' in data)
    if action=='save': require(isinstance(data.get('changes'),list) and all(isinstance(x,list) and len(x)==2 and isinstance(x[0],str) for x in data['changes']))
    with connect() as c:
        if action=='logout':
            session.clear()
            return jsonify({})
        if action in ('login','register'):
            name,pw=data.get('name'),data.get('password')
            require(isinstance(name,str) and 2<=len(name.strip())<=32 and isinstance(pw,str) and 8<=len(pw)<=128)
            name=name.strip()
            if action=='register':
                try:
                    execute(c,'INSERT INTO users(name,password) VALUES (?,?)',(name,generate_password_hash(pw)))
                except Exception as e:
                    if 'unique' in str(e).lower() or 'duplicate' in str(e).lower():
                        return jsonify(error='Username already taken.')
                    raise
            uid=execute(c,'SELECT id,password FROM users WHERE name=?',(name,)).fetchone()
            if not uid or not check_password_hash(uid[1],pw): return jsonify(error='Incorrect username or password.')
            session.clear()
            session['uid']=uid[0]
        u=session.get('uid')
        row=execute(c,'SELECT name,admin,rev FROM users WHERE id=?',(u,)).fetchone()
        if not row: return jsonify(guest=True)
        name,admin,rev=row
        if action=='predict':
            habits(data['start']); habits(data['values'])
            return jsonify(a=predict(data['start']),b=predict(data['values']))
        if action=='admin':
            if not admin: abort(403)
            counts=dict(execute(c,'SELECT kind,count(*) FROM records GROUP BY kind').fetchall())
            counts['students']=execute(c,'SELECT count(*) FROM users WHERE admin=FALSE' if DATABASE_URL else 'SELECT count(*) FROM users WHERE admin=0').fetchone()[0]
            return jsonify(counts)
        if action=='save':
            if not execute(c,'UPDATE users SET rev=rev+1 WHERE id=? AND rev=?',(u,data.get('rev'))).rowcount:
                return jsonify(error='Another tab changed this account. Reload before trying again.')
            rev+=1
            for kind,r in data['changes']:
                if kind=='delete':
                    require(r[0] in fields)
                    execute(c,'DELETE FROM records WHERE owner=? AND kind=? AND ref=?',(u,*r))
                else:
                    validate(kind,r)
                    if DATABASE_URL:
                        execute(c,'INSERT INTO records(owner,kind,ref,body) VALUES(?,?,?,?) ON CONFLICT(owner,kind,ref) DO UPDATE SET body=EXCLUDED.body, created_at=NOW()',
                                (u,kind,r['id'],json.dumps(r)))
                    else:
                        execute(c,'INSERT OR REPLACE INTO records VALUES(?,?,?,?)',(u,kind,r['id'],json.dumps(r)))
        state={k:[] for k in fields}
        order='created_at DESC' if DATABASE_URL else 'rowid DESC'
        for k,b in execute(c,f'SELECT kind,body FROM records WHERE owner=? ORDER BY {order}',(u,)).fetchall():
            state[k].append(json.loads(b))
        return jsonify(name=name,admin=bool(admin),rev=rev,state=state)

if __name__=='__main__':
    print('Open http://127.0.0.1:5000')
    app.run(debug=False)
