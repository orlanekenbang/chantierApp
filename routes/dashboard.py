from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from models.project import Project, ProjectMember, Alert
from models.communication import Notification
from extensions import db
from sqlalchemy import or_

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def index():
    # Get user's projects
    member_project_ids = db.session.query(ProjectMember.project_id).filter_by(
        user_id=current_user.id, active=True
    ).all()
    member_ids = [p[0] for p in member_project_ids]

    projects = Project.query.filter(
        or_(
            Project.created_by == current_user.id,
            Project.manager_id == current_user.id,
            Project.id.in_(member_ids)
        ),
        Project.archived == False
    ).order_by(Project.created_at.desc()).all()

    total_projects = len(projects)
    total_alerts = sum(p.active_alerts_count for p in projects)
    total_members = sum(p.members_count for p in projects)

    active_projects = [p for p in projects if p.status == 'active']
    completed_projects = [p for p in projects if p.status == 'completed']
    delayed_projects = [p for p in projects if p.status == 'delayed']

    unread_notifications = Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).order_by(Notification.created_at.desc()).limit(10).all()

    return render_template('dashboard/index.html',
        projects=projects,
        total_projects=total_projects,
        total_alerts=total_alerts,
        total_members=total_members,
        active_projects=len(active_projects),
        completed_projects=len(completed_projects),
        delayed_projects=len(delayed_projects),
        notifications=unread_notifications
    )

@dashboard_bp.route('/profile')
@login_required
def profile():
    return render_template('dashboard/profile.html')
