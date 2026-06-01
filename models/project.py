from extensions import db
from datetime import datetime
import uuid

class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), default=lambda: str(uuid.uuid4()), unique=True)
    name = db.Column(db.String(255), nullable=False)
    code = db.Column(db.String(100), unique=True)
    description = db.Column(db.Text)
    project_type = db.Column(db.String(100))
    client_name = db.Column(db.String(255))
    location_city = db.Column(db.String(100))
    location_district = db.Column(db.String(100))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    planned_start_date = db.Column(db.Date)
    planned_end_date = db.Column(db.Date)
    actual_start_date = db.Column(db.Date)
    actual_end_date = db.Column(db.Date)
    budget_estimated = db.Column(db.Float, default=0)
    budget_consumed = db.Column(db.Float, default=0)
    progress_percentage = db.Column(db.Float, default=0)
    status = db.Column(db.String(50), default='planned')
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    archived = db.Column(db.Boolean, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    manager = db.relationship('User', foreign_keys=[manager_id], backref='managed_projects')
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_projects')
    members = db.relationship('ProjectMember', backref='project', lazy=True, cascade='all, delete-orphan')
    tasks = db.relationship('Task', backref='project', lazy=True, cascade='all, delete-orphan')
    documents = db.relationship('Document', backref='project', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='project', lazy=True, cascade='all, delete-orphan')
    conversations = db.relationship('Conversation', backref='project', lazy=True)

    @property
    def status_label(self):
        labels = {
            'planned': 'Planifié', 'active': 'En cours',
            'paused': 'En pause', 'delayed': 'Retardé',
            'completed': 'Terminé', 'archived': 'Archivé', 'cancelled': 'Annulé'
        }
        return labels.get(self.status, self.status)

    @property
    def status_color(self):
        colors = {
            'planned': 'secondary', 'active': 'primary',
            'paused': 'warning', 'delayed': 'danger',
            'completed': 'success', 'archived': 'dark', 'cancelled': 'secondary'
        }
        return colors.get(self.status, 'secondary')

    @property
    def active_alerts_count(self):
        return Alert.query.filter_by(project_id=self.id, resolved=False).count()

    @property
    def members_count(self):
        return ProjectMember.query.filter_by(project_id=self.id, active=True).count()

    def generate_code(self):
        import random, string
        self.code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

class ProjectMember(db.Model):
    __tablename__ = 'project_members'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    speciality = db.Column(db.String(100))
    assigned_from = db.Column(db.Date, default=datetime.utcnow)
    assigned_to = db.Column(db.Date)
    active = db.Column(db.Boolean, default=True)
    assigned_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', foreign_keys=[user_id], backref='project_memberships')
    role = db.relationship('Role', backref='project_members')

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    parent_task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    priority = db.Column(db.String(20), default='normal')
    status = db.Column(db.String(30), default='todo')
    progress_percentage = db.Column(db.Float, default=0)
    start_date = db.Column(db.Date)
    due_date = db.Column(db.Date)
    completed_at = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    subtasks = db.relationship('Task', backref=db.backref('parent', remote_side='Task.id'))
    assignees = db.relationship('TaskAssignment', backref='task', lazy=True)

class TaskAssignment(db.Model):
    __tablename__ = 'task_assignments'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='task_assignments')

class Alert(db.Model):
    __tablename__ = 'alerts'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text)
    alert_type = db.Column(db.String(50), default='warning')
    resolved = db.Column(db.Boolean, default=False)
    resolved_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    creator = db.relationship('User', backref='alerts_created')

class ProjectActivityLog(db.Model):
    __tablename__ = 'project_activity_logs'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action_type = db.Column(db.String(100))
    entity_type = db.Column(db.String(100))
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='activity_logs')

class Invitation(db.Model):
    __tablename__ = 'invitations'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(30))
    speciality = db.Column(db.String(100))
    token = db.Column(db.String(100), unique=True)
    status = db.Column(db.String(30), default='pending')
    invited_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    inviter = db.relationship('User', backref='invitations_sent')
    project = db.relationship('Project', backref='invitations')
