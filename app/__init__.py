import os
import re
from flask import Flask, request
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from app.models import db, User

bcrypt = Bcrypt()
login_manager = LoginManager()
limiter = Limiter(key_func=get_remote_address)

def create_app():
    app = Flask(__name__)
    # Secret key Render ki private settings (environment variable) se aayegi,
    # code mein kabhi nahi likhni.
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-only-change-me')
    # Production mein DATABASE_URL (PostgreSQL) use hoga,
    # warna local SQLite chalega.
    db_url = os.environ.get('DATABASE_URL', 'sqlite:///pathflow.db')
    if db_url.startswith('postgres://'):
        db_url = db_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    limiter.init_app(app)

    login_manager.login_view = 'main.login'
    login_manager.login_message = 'Pehle login karo!'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    with app.app_context():
        db.create_all()


    # Google Analytics (GA4): sirf tab chalega jab Render mein
    # GA_MEASUREMENT_ID environment variable set ho. ID na ho toh
    # koi tracking script page mein nahi jayegi. ID hone par bhi
    # pehle visitor se consent manga jayega; "Allow" dabane par hi
    # Google ki script load hogi.
    ga_id = os.environ.get('GA_MEASUREMENT_ID', '').strip()
    if ga_id and re.fullmatch(r'G-[A-Z0-9]+', ga_id):
        @app.after_request
        def add_analytics(response):
            if response.mimetype != 'text/html' or response.direct_passthrough:
                return response
            if request.path in ('/dashboard', '/login', '/register', '/setup'):
                return response
            html = response.get_data(as_text=True)
            if '</body>' not in html or 'pathflow-analytics' in html:
                return response
            snippet = (
                '<script id="pathflow-analytics">'
                '(function(){var KEY="pathflow_analytics_consent";'
                'function load(){var s=document.createElement("script");'
                's.async=true;s.src="https://www.googletagmanager.com/gtag/js?id=' + ga_id + '";'
                'document.head.appendChild(s);window.dataLayer=window.dataLayer||[];'
                'function gtag(){dataLayer.push(arguments);}window.gtag=gtag;'
                'gtag("js",new Date());gtag("config","' + ga_id + '",{anonymize_ip:true});}'
                'var choice=null;try{choice=localStorage.getItem(KEY);}catch(e){}'
                'if(choice==="granted"){load();return;}'
                'if(choice==="denied"){return;}'
                'var bar=document.createElement("div");'
                'bar.setAttribute("role","region");bar.setAttribute("aria-label","Analytics consent");'
                'bar.style.cssText="position:fixed;left:12px;right:12px;bottom:12px;z-index:9999;'
                'background:#14142b;color:#fff;border:1px solid rgba(255,255,255,.2);'
                'border-radius:14px;padding:14px 16px;font:14px/1.5 Inter,system-ui,sans-serif;'
                'box-shadow:0 10px 30px rgba(0,0,0,.45)";'
                'bar.innerHTML="Hum website behtar banane ke liye Google Analytics use karna chahte hain. '
                'Allow karne par hi analytics chalega. <a href=\"/privacy\" style=\"color:#a78bfa\">Privacy</a> "'
                '+"<button id=\"pf-ga-allow\" style=\"margin:6px 6px 0 0;padding:8px 16px;border:0;'
                'border-radius:999px;background:#667eea;color:#fff;font-weight:600\">Allow</button>"'
                '+"<button id=\"pf-ga-deny\" style=\"margin-top:6px;padding:8px 16px;border-radius:999px;'
                'background:transparent;color:#fff;border:1px solid rgba(255,255,255,.4)\">No thanks</button>";'
                'document.body.appendChild(bar);'
                'document.getElementById("pf-ga-allow").onclick=function(){'
                'try{localStorage.setItem(KEY,"granted");}catch(e){}bar.remove();load();};'
                'document.getElementById("pf-ga-deny").onclick=function(){'
                'try{localStorage.setItem(KEY,"denied");}catch(e){}bar.remove();};'
                '})();</script>'
            )
            response.set_data(html.replace('</body>', snippet + '</body>', 1))
            return response

    from app.routes import main
    app.register_blueprint(main)

    return app
