from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from models.project import Project, ProjectMember, Task, Alert, ProjectActivityLog
from models.document import DocumentCategory
from models.communication import Conversation, ConversationParticipant
from extensions import db
from datetime import datetime, date
import random, string

projects_bp = Blueprint('projects', __name__, url_prefix='/projects')

def log_activity(project_id, action_type, description):
    log = ProjectActivityLog(
        project_id=project_id, user_id=current_user.id,
        action_type=action_type, description=description
    )
    db.session.add(log)

@projects_bp.route('/')
@login_required
def index():
    return redirect(url_for('dashboard.index'))

@projects_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Le nom du projet est obligatoire.', 'danger')
            return render_template('projects/new.html')

        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

        start_str = request.form.get('planned_start_date')
        end_str = request.form.get('planned_end_date')
        start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else None
        end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else None

        project = Project(
            name=name, code=code,
            description=request.form.get('description', ''),
            project_type=request.form.get('project_type', ''),
            client_name=request.form.get('client_name', ''),
            location_city=request.form.get('location_city', ''),
            location_district=request.form.get('location_district', ''),
            budget_estimated=float(request.form.get('budget_estimated', 0) or 0),
            planned_start_date=start_date,
            planned_end_date=end_date,
            status='planned',
            created_by=current_user.id,
            manager_id=current_user.id
        )
        db.session.add(project)
        db.session.flush()

        # Add creator as member
        member = ProjectMember(
            project_id=project.id, user_id=current_user.id, active=True
        )
        db.session.add(member)

        # Create default folder structure
        default_folders = [
            ('Plans', 'bi-map', [
                ('Plans architecturaux', 'bi-building'),
                ('Plans structurels', 'bi-bricks'),
                ('Plans électriques', 'bi-lightning'),
                ('Plans plomberie', 'bi-droplet'),
            ]),
            ('Documents techniques', 'bi-file-earmark-text', [
                ('Cahier des charges', 'bi-book'),
                ('Devis', 'bi-calculator'),
                ('Contrats', 'bi-file-earmark-check'),
            ]),
            ('Rapports', 'bi-clipboard-data', [
                ('Rapports hebdomadaires', 'bi-calendar-week'),
                ('Rapports d\'inspection', 'bi-search'),
            ]),
            ('Photos & Vidéos', 'bi-camera', []),
            ('Financier', 'bi-currency-dollar', [
                ('Factures', 'bi-receipt'),
                ('Bons de commande', 'bi-cart'),
            ]),
            ('Électricité', 'bi-lightning-charge', []),
            ('Plomberie', 'bi-water', []),
            ('Menuiserie', 'bi-tools', []),
        ]

        for fname, ficon, children in default_folders:
            cat = DocumentCategory(
                name=fname, icon=ficon, project_id=project.id
            )
            db.session.add(cat)
            db.session.flush()
            for cname, cicon in children:
                child = DocumentCategory(
                    name=cname, icon=cicon,
                    project_id=project.id, parent_id=cat.id
                )
                db.session.add(child)

        # Create project conversation
        conv = Conversation(
            project_id=project.id, type='project',
            title=f"Discussion - {name}", created_by=current_user.id
        )
        db.session.add(conv)
        db.session.flush()

        participant = ConversationParticipant(
            conversation_id=conv.id, user_id=current_user.id
        )
        db.session.add(participant)

        log_activity(project.id, 'project.create', f'Projet "{name}" créé')
        db.session.commit()

        flash(f'Projet "{name}" créé avec succès.', 'success')
        return redirect(url_for('projects.detail', project_id=project.id))

    return render_template('projects/new.html')

@projects_bp.route('/<int:project_id>')
@login_required
def detail(project_id):
    project = Project.query.get_or_404(project_id)
    members = ProjectMember.query.filter_by(project_id=project_id, active=True).all()
    tasks = Task.query.filter_by(project_id=project_id).order_by(Task.created_at.desc()).limit(10).all()
    alerts = Alert.query.filter_by(project_id=project_id, resolved=False).order_by(Alert.created_at.desc()).all()
    folders = DocumentCategory.query.filter_by(project_id=project_id, parent_id=None).all()
    logs = ProjectActivityLog.query.filter_by(project_id=project_id).order_by(
        ProjectActivityLog.created_at.desc()).limit(15).all()

    # Stats for chart
    tasks_todo = Task.query.filter_by(project_id=project_id, status='todo').count()
    tasks_progress = Task.query.filter_by(project_id=project_id, status='in_progress').count()
    tasks_done = Task.query.filter_by(project_id=project_id, status='completed').count()

    return render_template('projects/detail.html',
        project=project, members=members, tasks=tasks,
        alerts=alerts, folders=folders, logs=logs,
        tasks_todo=tasks_todo, tasks_progress=tasks_progress, tasks_done=tasks_done
    )

@projects_bp.route('/<int:project_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(project_id):
    project = Project.query.get_or_404(project_id)
    if request.method == 'POST':
        project.name = request.form.get('name', project.name)
        project.description = request.form.get('description', project.description)
        project.status = request.form.get('status', project.status)
        project.location_city = request.form.get('location_city', project.location_city)
        project.client_name = request.form.get('client_name', project.client_name)
        progress = request.form.get('progress_percentage')
        if progress:
            project.progress_percentage = float(progress)
        budget = request.form.get('budget_estimated')
        if budget:
            project.budget_estimated = float(budget)
        db.session.commit()
        log_activity(project_id, 'project.edit', f'Projet "{project.name}" modifié')
        db.session.commit()
        flash('Projet mis à jour avec succès.', 'success')
        return redirect(url_for('projects.detail', project_id=project_id))
    return render_template('projects/edit.html', project=project)

@projects_bp.route('/<int:project_id>/folders')
@login_required
def folders(project_id):
    project = Project.query.get_or_404(project_id)
    root_folders = DocumentCategory.query.filter_by(project_id=project_id, parent_id=None).all()
    return render_template('projects/folders.html', project=project, folders=root_folders)

@projects_bp.route('/<int:project_id>/folders/add', methods=['POST'])
@login_required
def add_folder(project_id):
    name = request.form.get('name', '').strip()
    parent_id = request.form.get('parent_id') or None
    if name:
        cat = DocumentCategory(name=name, project_id=project_id, parent_id=parent_id)
        db.session.add(cat)
        db.session.commit()
        flash('Dossier créé avec succès.', 'success')
    return redirect(url_for('projects.folders', project_id=project_id))

@projects_bp.route('/<int:project_id>/alerts/add', methods=['POST'])
@login_required
def add_alert(project_id):
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    alert_type = request.form.get('alert_type', 'warning')
    if title:
        alert = Alert(
            project_id=project_id, created_by=current_user.id,
            title=title, content=content, alert_type=alert_type
        )
        db.session.add(alert)
        db.session.commit()
        flash('Alerte créée.', 'success')
    return redirect(request.referrer or url_for('projects.detail', project_id=project_id))

@projects_bp.route('/<int:project_id>/alerts/<int:alert_id>/resolve', methods=['POST'])
@login_required
def resolve_alert(project_id, alert_id):
    alert = Alert.query.get_or_404(alert_id)
    alert.resolved = True
    alert.resolved_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'success': True})

@projects_bp.route('/<int:project_id>/tasks/add', methods=['POST'])
@login_required
def add_task(project_id):
    title = request.form.get('title', '').strip()
    if title:
        task = Task(
            project_id=project_id, title=title,
            description=request.form.get('description', ''),
            priority=request.form.get('priority', 'normal'),
            status='todo', created_by=current_user.id
        )
        db.session.add(task)
        db.session.commit()
        flash('Tâche ajoutée.', 'success')
    return redirect(url_for('projects.detail', project_id=project_id))

@projects_bp.route('/<int:project_id>/stats')
@login_required
def stats(project_id):
    project = Project.query.get_or_404(project_id)
    tasks = Task.query.filter_by(project_id=project_id).all()
    members = ProjectMember.query.filter_by(project_id=project_id, active=True).all()
    alerts_all = Alert.query.filter_by(project_id=project_id).all()
    return render_template('projects/stats.html',
        project=project, tasks=tasks, members=members, alerts=alerts_all
    )
