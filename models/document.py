from extensions import db
from datetime import datetime
import uuid

class DocumentCategory(db.Model):
    __tablename__ = 'document_categories'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('document_categories.id'))
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(50), default='folder')
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'))
    children = db.relationship('DocumentCategory', backref=db.backref('parent', remote_side='DocumentCategory.id'))
    documents = db.relationship('Document', backref='category', lazy=True)

class DocumentType(db.Model):
    __tablename__ = 'document_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)

class Document(db.Model):
    __tablename__ = 'documents'
    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), default=lambda: str(uuid.uuid4()), unique=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'))
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    document_type_id = db.Column(db.Integer, db.ForeignKey('document_types.id'))
    category_id = db.Column(db.Integer, db.ForeignKey('document_categories.id'))
    confidentiality_level = db.Column(db.String(30), default='normal')
    file_name = db.Column(db.String(255))
    original_name = db.Column(db.String(255))
    file_extension = db.Column(db.String(20))
    mime_type = db.Column(db.String(100))
    file_size = db.Column(db.Integer)
    storage_path = db.Column(db.Text)
    version = db.Column(db.Integer, default=1)
    is_archived = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    uploader = db.relationship('User', backref='documents_uploaded')
    doc_type = db.relationship('DocumentType', backref='documents')

    @property
    def file_size_human(self):
        if not self.file_size:
            return 'N/A'
        size = self.file_size
        for unit in ['o', 'Ko', 'Mo', 'Go']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} To"

    @property
    def icon_class(self):
        ext_map = {
            'pdf': 'bi-file-pdf', 'doc': 'bi-file-word', 'docx': 'bi-file-word',
            'xls': 'bi-file-excel', 'xlsx': 'bi-file-excel', 'ppt': 'bi-file-ppt',
            'pptx': 'bi-file-ppt', 'jpg': 'bi-file-image', 'jpeg': 'bi-file-image',
            'png': 'bi-file-image', 'mp4': 'bi-file-play', 'avi': 'bi-file-play',
            'zip': 'bi-file-zip', 'rar': 'bi-file-zip'
        }
        ext = (self.file_extension or '').lower().strip('.')
        return ext_map.get(ext, 'bi-file-earmark')
