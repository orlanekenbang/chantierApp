from flask import Blueprint, render_template, redirect, url_for, request, flash, send_file, jsonify
from flask_login import login_required, current_user
from models.document import Document, DocumentCategory, DocumentType
from models.project import Project, ProjectMember, Invitation
from models.communication import Conversation, Message, ConversationParticipant, Notification, ProjectReport
from models.user import User, Role
from extensions import db
from datetime import datetime, timedelta
import os, secrets, uuid

documents_bp = Blueprint('documents', __name__, url_prefix='/documents')
members_bp = Blueprint('members', __name__, url_prefix='/members')
chat_bp = Blueprint('chat', __name__, url_prefix='/chat')
reports_bp = Blueprint('reports', __name__, url_prefix='/reports')
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# ============ DOCUMENTS ============

@documents_bp.route('/project/<int:project_id>')
@login_required
def project_docs(project_id):
    project = Project.query.get_or_404(project_id)
    category_id = request.args.get('category_id', type=int)
    folders = DocumentCategory.query.filter_by(project_id=project_id, parent_id=None).all()
    
    query = Document.query.filter_by(project_id=project_id, is_archived=False)
    if category_id:
        query = query.filter_by(category_id=category_id)
    docs = query.order_by(Document.created_at.desc()).all()
    
    current_folder = DocumentCategory.query.get(category_id) if category_id else None
    sub_folders = DocumentCategory.query.filter_by(
        project_id=project_id, parent_id=category_id
    ).all() if category_id else []

    return render_template('documents/list.html',
        project=project, folders=folders, docs=docs,
        current_folder=current_folder, sub_folders=sub_folders,
        category_id=category_id
    )

@documents_bp.route('/upload/<int:project_id>', methods=['POST'])
@login_required
def upload(project_id):
    project = Project.query.get_or_404(project_id)
    file = request.files.get('file')
    if not file or file.filename == '':
        flash('Aucun fichier sélectionné.', 'danger')
        return redirect(request.referrer)

    from werkzeug.utils import secure_filename
    from flask import current_app
    filename = secure_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], str(project_id))
    os.makedirs(upload_dir, exist_ok=True)
    save_path = os.path.join(upload_dir, unique_name)
    file.save(save_path)

    doc = Document(
        project_id=project_id,
        uploaded_by=current_user.id,
        title=request.form.get('title', filename),
        description=request.form.get('description', ''),
        category_id=request.form.get('category_id') or None,
        file_name=unique_name,
        original_name=filename,
        file_extension=ext,
        mime_type=file.content_type,
        file_size=os.path.getsize(save_path),
        storage_path=save_path,
        confidentiality_level=request.form.get('confidentiality', 'normal')
    )
    db.session.add(doc)
    db.session.commit()
    flash('Document téléversé avec succès.', 'success')
    return redirect(request.referrer or url_for('documents.project_docs', project_id=project_id))

@documents_bp.route('/download/<int:doc_id>')
@login_required
def download(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if os.path.exists(doc.storage_path):
        return send_file(doc.storage_path, as_attachment=True, download_name=doc.original_name)
    flash('Fichier introuvable.', 'danger')
    return redirect(request.referrer)

# ============ MEMBERS ============

@members_bp.route('/project/<int:project_id>')
@login_required
def project_members(project_id):
    project = Project.query.get_or_404(project_id)
    members = ProjectMember.query.filter_by(project_id=project_id, active=True).all()
    roles = Role.query.all()
    invitations = Invitation.query.filter_by(project_id=project_id).order_by(Invitation.created_at.desc()).all()
    return render_template('members/list.html',
        project=project, members=members, roles=roles, invitations=invitations
    )

@members_bp.route('/project/<int:project_id>/invite', methods=['POST'])
@login_required
def invite(project_id):
    project = Project.query.get_or_404(project_id)
    identifier = request.form.get('identifier', '').strip()
    speciality = request.form.get('speciality', '')
    role_id = request.form.get('role_id')

    existing_user = User.query.filter(
        (User.email == identifier) | (User.phone == identifier)
    ).first()

    if existing_user:
        existing = ProjectMember.query.filter_by(
            project_id=project_id, user_id=existing_user.id
        ).first()
        if not existing:
            member = ProjectMember(
                project_id=project_id, user_id=existing_user.id,
                role_id=role_id or None, speciality=speciality,
                assigned_by=current_user.id, active=True
            )
            db.session.add(member)

            # Add to conversation
            conv = Conversation.query.filter_by(project_id=project_id).first()
            if conv:
                participant = ConversationParticipant(
                    conversation_id=conv.id, user_id=existing_user.id
                )
                db.session.add(participant)

            notif = Notification(
                user_id=existing_user.id,
                title=f'Invitation au projet',
                content=f'Vous avez été ajouté au projet "{project.name}"',
                type='invitation'
            )
            db.session.add(notif)
            db.session.commit()
            flash(f'{existing_user.full_name} a été ajouté au projet.', 'success')
        else:
            flash('Cet utilisateur est déjà membre du projet.', 'warning')
    else:
        token = secrets.token_urlsafe(32)
        inv = Invitation(
            project_id=project_id, email=identifier if '@' in identifier else None,
            phone=identifier if '@' not in identifier else None,
            speciality=speciality, token=token,
            invited_by=current_user.id,
            expires_at=datetime.utcnow() + timedelta(days=7)
        )
        db.session.add(inv)
        db.session.commit()
        flash(f'Invitation envoyée à {identifier}. (Lien: /invite/{token})', 'info')

    return redirect(url_for('members.project_members', project_id=project_id))

@members_bp.route('/project/<int:project_id>/remove/<int:member_id>', methods=['POST'])
@login_required
def remove_member(project_id, member_id):
    member = ProjectMember.query.get_or_404(member_id)
    member.active = False
    db.session.commit()
    flash('Membre retiré du projet.', 'success')
    return redirect(url_for('members.project_members', project_id=project_id))

# ============ CHAT ============

@chat_bp.route('/project/<int:project_id>')
@login_required
def project_chat(project_id):
    project = Project.query.get_or_404(project_id)
    conv = Conversation.query.filter_by(project_id=project_id).first()
    messages = []
    if conv:
        messages = Message.query.filter_by(
            conversation_id=conv.id
        ).order_by(Message.created_at.asc()).all()
    return render_template('chat/project.html',
        project=project, conversation=conv, messages=messages
    )

@chat_bp.route('/project/<int:project_id>/send', methods=['POST'])
@login_required
def send_message(project_id):
    project = Project.query.get_or_404(project_id)
    conv = Conversation.query.filter_by(project_id=project_id).first()
    text = request.form.get('message', '').strip()
    if conv and text:
        msg = Message(conversation_id=conv.id, sender_id=current_user.id, message=text)
        db.session.add(msg)
        db.session.commit()
    return redirect(url_for('chat.project_chat', project_id=project_id))

@chat_bp.route('/project/<int:project_id>/messages')
@login_required
def get_messages(project_id):
    conv = Conversation.query.filter_by(project_id=project_id).first()
    if not conv:
        return jsonify([])
    msgs = Message.query.filter_by(conversation_id=conv.id).order_by(Message.created_at.asc()).all()
    return jsonify([{
        'id': m.id,
        'sender': m.sender.full_name if m.sender else 'Inconnu',
        'sender_id': m.sender_id,
        'message': m.message,
        'time': m.created_at.strftime('%H:%M'),
        'date': m.created_at.strftime('%d/%m/%Y')
    } for m in msgs])

# ============ REPORTS ============

@reports_bp.route('/project/<int:project_id>')
@login_required
def project_reports(project_id):
    project = Project.query.get_or_404(project_id)
    reports = ProjectReport.query.filter_by(project_id=project_id).order_by(
        ProjectReport.created_at.desc()).all()
    can_create = current_user.has_permission('report.create') or \
                 project.created_by == current_user.id or \
                 project.manager_id == current_user.id
    return render_template('reports/list.html',
        project=project, reports=reports, can_create=can_create
    )

@reports_bp.route('/project/<int:project_id>/new', methods=['GET', 'POST'])
@login_required
def new_report(project_id):
    project = Project.query.get_or_404(project_id)
    if request.method == 'POST':
        report = ProjectReport(
            project_id=project_id,
            title=request.form.get('title', '').strip(),
            report_type=request.form.get('report_type', 'weekly'),
            content=request.form.get('content', ''),
            week_number=request.form.get('week_number', type=int),
            created_by=current_user.id
        )
        db.session.add(report)
        db.session.commit()
        flash('Rapport créé avec succès.', 'success')
        return redirect(url_for('reports.project_reports', project_id=project_id))
    return render_template('reports/new.html', project=project)

@reports_bp.route('/<int:report_id>')
@login_required
def view_report(report_id):
    report = ProjectReport.query.get_or_404(report_id)
    return render_template('reports/view.html', report=report, project=report.project)

# ============ ADMIN ============

@admin_bp.route('/')
@login_required
def index():
    if not current_user.is_admin():
        flash('Accès refusé.', 'danger')
        return redirect(url_for('dashboard.index'))
    users = User.query.filter_by(deleted_at=None).all()
    projects = Project.query.all()
    roles = Role.query.all()
    return render_template('admin/index.html', users=users, projects=projects, roles=roles)

@admin_bp.route('/users/<int:user_id>/role', methods=['POST'])
@login_required
def assign_role(user_id):
    if not current_user.is_admin():
        return jsonify({'error': 'Accès refusé'}), 403
    user = User.query.get_or_404(user_id)
    role_id = request.form.get('role_id', type=int)
    role = Role.query.get(role_id)
    if role and role not in user.roles:
        user.roles.append(role)
        db.session.commit()
        flash(f'Rôle "{role.name}" assigné à {user.full_name}.', 'success')
    return redirect(url_for('admin.index'))

@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
def toggle_user(user_id):
    if not current_user.is_admin():
        return jsonify({'error': 'Accès refusé'}), 403
    user = User.query.get_or_404(user_id)
    user.status = 'suspended' if user.status == 'active' else 'active'
    db.session.commit()
    flash(f'Statut de {user.full_name} mis à jour.', 'success')
    return redirect(url_for('admin.index'))
