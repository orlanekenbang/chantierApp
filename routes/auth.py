from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from models.user import User, LoginHistory, PasswordReset
from extensions import db
from datetime import datetime, timedelta
import secrets

auth_bp = Blueprint('auth', __name__)

SPECIALITIES = [
    'Administration', 'Ingénieur Génie Civil', 'Ingénieur Structures',
    'Architecte', 'Conducteur de travaux', 'Chef de chantier',
    'Technicien BTP', 'Électricien', 'Plombier', 'Maçon',
    'Menuisier', 'Carreleur', 'Peintre', 'Soudeur',
    'Topographe', 'Géomètre', 'Client / Maître d\'ouvrage',
    'Fournisseur', 'Contrôleur technique', 'Autre'
]

@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        speciality = request.form.get('speciality', '')
        job_title = request.form.get('job_title', '').strip()
        address = request.form.get('address', '').strip()

        errors = []
        if not all([first_name, last_name, username, email, password]):
            errors.append('Veuillez remplir tous les champs obligatoires.')
        if password != confirm_password:
            errors.append('Les mots de passe ne correspondent pas.')
        if len(password) < 8:
            errors.append('Le mot de passe doit contenir au moins 8 caractères.')
        if User.query.filter_by(email=email).first():
            errors.append('Cette adresse e-mail est déjà utilisée.')
        if User.query.filter_by(username=username).first():
            errors.append('Ce nom d\'utilisateur est déjà pris.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/register.html', specialities=SPECIALITIES,
                                   form_data=request.form)

        from models.user import Role
        user = User(
            first_name=first_name, last_name=last_name,
            username=username, email=email, phone=phone,
            job_title=job_title or speciality,
            speciality=speciality, address=address,
            status='active', email_verified=True
        )
        user.set_password(password)

        default_role = Role.query.filter_by(name='Visiteur').first()
        if default_role:
            user.roles.append(default_role)

        db.session.add(user)
        db.session.commit()
        flash('Compte créé avec succès. Vous pouvez maintenant vous connecter.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', specialities=SPECIALITIES)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)

        user = User.query.filter(
            (User.email == identifier) | (User.username == identifier)
        ).first()

        if user and user.check_password(password) and user.status == 'active':
            login_user(user, remember=bool(remember))
            user.last_login_at = datetime.utcnow()

            log = LoginHistory(user_id=user.id,
                               ip_address=request.remote_addr,
                               login_at=datetime.utcnow(),
                               status='success')
            db.session.add(log)
            db.session.commit()

            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        else:
            flash('Identifiant ou mot de passe incorrect.', 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Vous avez été déconnecté avec succès.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.query.filter_by(email=email).first()
        if user:
            token = secrets.token_urlsafe(32)
            reset = PasswordReset(
                user_id=user.id, token=token,
                expires_at=datetime.utcnow() + timedelta(hours=2)
            )
            db.session.add(reset)
            db.session.commit()
        flash('Si cette adresse e-mail est enregistrée, vous recevrez un lien de réinitialisation.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/forgot_password.html')

@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    reset = PasswordReset.query.filter_by(token=token, used_at=None).first()
    if not reset or reset.expires_at < datetime.utcnow():
        flash('Ce lien est invalide ou expiré.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if password != confirm:
            flash('Les mots de passe ne correspondent pas.', 'danger')
        elif len(password) < 8:
            flash('Le mot de passe doit contenir au moins 8 caractères.', 'danger')
        else:
            reset.user.set_password(password)
            reset.used_at = datetime.utcnow()
            db.session.commit()
            flash('Mot de passe réinitialisé avec succès.', 'success')
            return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', token=token)
