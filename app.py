import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from zoneinfo import ZoneInfo
from functools import wraps
from flask import (
    Flask, request, jsonify, session, send_from_directory
)
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from werkzeug.utils import secure_filename
from config import Config

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.config.from_object(Config)
CORS(app, supports_credentials=True)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

NPT = ZoneInfo('Asia/Kathmandu')

def now_npt():
    return datetime.now(NPT)

def npt_str(fmt='%Y-%m-%d %H:%M:%S'):
    return now_npt().strftime(fmt)

def npt_date():
    return now_npt().strftime('%Y-%m-%d')


# Role permissions
# owner (Argon) = full access
# developer (Manzil) = projects, services
# marketing (Bashu) = testimonials, messages, settings contact
# helper (Sagar) = view messages, add testimonials
PERMISSIONS = {
    'owner': {
        'team', 'projects', 'services', 'testimonials', 'messages', 'settings',
        'users', 'activity', 'stats', 'marketing', 'finance', 'devtools',
        'blog', 'leads', 'tickets', 'faq', 'pricing', 'media', 'backup', 'quotes', 'invoices', 'payments', 'clients', 'kanban'
    },
    'developer': {'projects', 'services', 'activity', 'stats', 'devtools', 'tickets'},
    'marketing': {
        'testimonials', 'messages', 'settings', 'activity', 'stats',
        'marketing', 'finance', 'blog', 'leads', 'faq', 'pricing'
    },
    'helper': {'testimonials', 'messages', 'activity', 'stats', 'marketing', 'leads'},
}


# ==================== MODELS ====================

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    full_name = db.Column(db.String(100), default='')
    role = db.Column(db.String(30), default='helper')  # owner, developer, marketing, helper
    team_id = db.Column(db.Integer, nullable=True)
    active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name or self.username,
            'role': self.role,
            'team_id': self.team_id,
            'active': self.active,
            'permissions': list(PERMISSIONS.get(self.role, set()))
        }


class Team(db.Model):
    __tablename__ = 'team'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default='')
    image = db.Column(db.String(500), default='')
    email = db.Column(db.String(150), default='')
    social_links = db.Column(db.Text, default='{}')

    def to_dict(self):
        try:
            social = json.loads(self.social_links) if self.social_links else {}
        except Exception:
            social = {}
        return {
            'id': self.id, 'name': self.name, 'position': self.position,
            'description': self.description or '', 'image': self.image or '',
            'email': self.email or '',
            'social_links': social
        }


class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    category = db.Column(db.String(100), default='')
    technology = db.Column(db.String(300), default='')
    image = db.Column(db.String(500), default='')
    link = db.Column(db.String(500), default='')

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'description': self.description or '',
            'category': self.category or '', 'technology': self.technology or '',
            'image': self.image or '', 'link': self.link or ''
        }


class Service(db.Model):
    __tablename__ = 'services'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default='')
    icon = db.Column(db.String(100), default='bi-code-slash')

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title,
            'description': self.description or '', 'icon': self.icon or 'bi-code-slash'
        }


class Testimonial(db.Model):
    __tablename__ = 'testimonials'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    image = db.Column(db.String(500), default='')
    review = db.Column(db.Text, default='')
    rating = db.Column(db.Integer, default=5)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'image': self.image or '',
            'review': self.review or '', 'rating': self.rating or 5
        }


class Message(db.Model):
    __tablename__ = 'messages'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(50), default='')
    message = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'email': self.email,
            'phone': self.phone or '', 'message': self.message,
            'date': self.date.strftime('%Y-%m-%d %H:%M:%S') if self.date else ''
        }


class Settings(db.Model):
    __tablename__ = 'settings'
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(100), default='BAM Studio')
    logo = db.Column(db.String(500), default='')
    tagline = db.Column(db.String(200), default='Build. Art. Motion')
    hero_text = db.Column(db.Text, default='Building Digital Experiences Through Creativity and Technology')
    about_text = db.Column(db.Text, default='')
    contact = db.Column(db.Text, default='{}')
    social_links = db.Column(db.Text, default='{}')
    hero_bg = db.Column(db.String(500), default='')
    site_bg = db.Column(db.String(500), default='')

    def to_dict(self):
        try:
            contact = json.loads(self.contact) if self.contact else {}
        except Exception:
            contact = {}
        try:
            social = json.loads(self.social_links) if self.social_links else {}
        except Exception:
            social = {}
        return {
            'id': self.id, 'company_name': self.company_name or 'BAM Studio',
            'logo': self.logo or '', 'tagline': self.tagline or 'Build. Art. Motion',
            'hero_text': self.hero_text or '', 'about_text': self.about_text or '',
            'contact': contact, 'social_links': social,
            'hero_bg': self.hero_bg or '', 'site_bg': self.site_bg or ''
        }


class Activity(db.Model):
    __tablename__ = 'activities'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=True)
    user_name = db.Column(db.String(100), default='')
    action = db.Column(db.String(50), default='')  # created, updated, deleted, login
    target = db.Column(db.String(50), default='')  # project, team, message...
    detail = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.user_name or 'System',
            'action': self.action,
            'target': self.target,
            'detail': self.detail or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else ''
        }


class MarketingLog(db.Model):
    """Marketing: ka gayo, ke garyo, campaign, leads"""
    __tablename__ = 'marketing_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(100), default='')
    date = db.Column(db.String(20), default='')  # YYYY-MM-DD
    location = db.Column(db.String(200), default='')  # ka gayo
    activity = db.Column(db.String(200), default='')  # ke garyo
    channel = db.Column(db.String(100), default='')  # FB, IG, Google, Offline
    campaign = db.Column(db.String(200), default='')
    leads = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'user_name': self.user_name or '',
            'date': self.date or '', 'location': self.location or '',
            'activity': self.activity or '', 'channel': self.channel or '',
            'campaign': self.campaign or '', 'leads': self.leads or 0,
            'notes': self.notes or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class FinanceEntry(db.Model):
    """Finance: income / expense, ka bata aayo, ka gayo"""
    __tablename__ = 'finance_entries'
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(100), default='')
    date = db.Column(db.String(20), default='')
    entry_type = db.Column(db.String(20), default='income')  # income | expense
    amount = db.Column(db.Float, default=0)
    category = db.Column(db.String(100), default='')  # project, ads, salary, tools...
    source = db.Column(db.String(200), default='')  # client/project or expense target
    description = db.Column(db.Text, default='')
    payment_status = db.Column(db.String(30), default='paid')  # paid, pending
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'user_name': self.user_name or '',
            'date': self.date or '', 'entry_type': self.entry_type or 'income',
            'amount': self.amount or 0, 'category': self.category or '',
            'source': self.source or '', 'description': self.description or '', 'payment_status': self.payment_status or 'paid',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class DevTask(db.Model):
    """Developer: tasks, progress, time, status"""
    __tablename__ = 'dev_tasks'
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(100), default='')
    title = db.Column(db.String(200), nullable=False)
    project = db.Column(db.String(200), default='')
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(30), default='todo')  # todo, in_progress, blocked, done
    progress = db.Column(db.Integer, default=0)  # 0-100
    hours = db.Column(db.Float, default=0)
    tech = db.Column(db.String(200), default='')
    deadline = db.Column(db.String(20), default='')
    assigned_to = db.Column(db.String(100), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'user_name': self.user_name or '',
            'title': self.title, 'project': self.project or '',
            'description': self.description or '', 'status': self.status or 'todo',
            'progress': self.progress or 0, 'hours': self.hours or 0,
            'tech': self.tech or '', 'deadline': self.deadline or '', 'assigned_to': self.assigned_to or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else '',
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M') if self.updated_at else ''
        }



class Notification(db.Model):
    """In-app notifications for Argon / owner when others make changes"""
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    for_role = db.Column(db.String(30), default='owner')  # target audience
    from_user = db.Column(db.String(100), default='')
    title = db.Column(db.String(200), default='')
    body = db.Column(db.Text, default='')
    target = db.Column(db.String(50), default='')  # marketing, finance, etc.
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'from_user': self.from_user or '',
            'title': self.title or '',
            'body': self.body or '',
            'target': self.target or '',
            'is_read': bool(self.is_read),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else ''
        }



class BlogPost(db.Model):
    __tablename__ = 'blog_posts'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(250), nullable=False)
    slug = db.Column(db.String(250), default='')
    content = db.Column(db.Text, default='')
    excerpt = db.Column(db.Text, default='')
    image = db.Column(db.String(500), default='')
    author = db.Column(db.String(100), default='')
    status = db.Column(db.String(20), default='draft')  # draft, published
    seo_title = db.Column(db.String(200), default='')
    seo_description = db.Column(db.String(300), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'slug': self.slug or '',
            'content': self.content or '', 'excerpt': self.excerpt or '',
            'image': self.image or '', 'author': self.author or '',
            'status': self.status or 'draft',
            'seo_title': self.seo_title or '', 'seo_description': self.seo_description or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else '',
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M') if self.updated_at else ''
        }


class FAQ(db.Model):
    __tablename__ = 'faqs'
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(300), nullable=False)
    answer = db.Column(db.Text, default='')
    sort_order = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {'id': self.id, 'question': self.question, 'answer': self.answer or '', 'sort_order': self.sort_order or 0}


class PricingPackage(db.Model):
    __tablename__ = 'pricing_packages'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.String(50), default='')
    description = db.Column(db.Text, default='')
    features = db.Column(db.Text, default='')  # newline or JSON list
    highlighted = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)

    def to_dict(self):
        feats = self.features or ''
        try:
            fl = json.loads(feats) if feats.strip().startswith('[') else [x.strip() for x in feats.split('\n') if x.strip()]
        except Exception:
            fl = [x.strip() for x in feats.split('\n') if x.strip()]
        return {
            'id': self.id, 'name': self.name, 'price': self.price or '',
            'description': self.description or '', 'features': fl,
            'features_raw': feats, 'highlighted': bool(self.highlighted),
            'sort_order': self.sort_order or 0
        }


class Lead(db.Model):
    __tablename__ = 'leads'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), default='')
    email = db.Column(db.String(150), default='')
    phone = db.Column(db.String(50), default='')
    source = db.Column(db.String(100), default='')
    status = db.Column(db.String(30), default='new')  # new, contacted, proposal, won, lost
    notes = db.Column(db.Text, default='')
    assigned_to = db.Column(db.String(100), default='')
    deal_amount = db.Column(db.Float, default=0)  # when won: deal close amount
    project_deadline = db.Column(db.String(50), default='')  # when won: project complete by
    project_timeline = db.Column(db.String(100), default='')  # e.g. "30 days", "2 months"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name or '', 'email': self.email or '',
            'phone': self.phone or '', 'source': self.source or '',
            'status': self.status or 'new', 'notes': self.notes or '',
            'assigned_to': self.assigned_to or '',
            'deal_amount': self.deal_amount or 0,
            'project_deadline': self.project_deadline or '',
            'project_timeline': self.project_timeline or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else '',
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M') if self.updated_at else ''
        }


class Ticket(db.Model):
    __tablename__ = 'tickets'
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(30), default='open')  # open, in_progress, closed
    priority = db.Column(db.String(20), default='medium')
    client_name = db.Column(db.String(100), default='')
    client_email = db.Column(db.String(150), default='')
    assigned_to = db.Column(db.String(100), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'subject': self.subject, 'description': self.description or '',
            'status': self.status or 'open', 'priority': self.priority or 'medium',
            'client_name': self.client_name or '', 'client_email': self.client_email or '',
            'assigned_to': self.assigned_to or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Newsletter(db.Model):
    __tablename__ = 'newsletter'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'email': self.email,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class QuoteRequest(db.Model):
    __tablename__ = 'quote_requests'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), default='')
    email = db.Column(db.String(150), default='')
    phone = db.Column(db.String(50), default='')
    package = db.Column(db.String(100), default='')
    budget = db.Column(db.String(50), default='')
    message = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name or '', 'email': self.email or '',
            'phone': self.phone or '', 'package': self.package or '',
            'budget': self.budget or '', 'message': self.message or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class TaskComment(db.Model):
    __tablename__ = 'task_comments'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, nullable=False)
    user_name = db.Column(db.String(100), default='')
    comment = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'task_id': self.task_id, 'user_name': self.user_name or '',
            'comment': self.comment or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }



class Invoice(db.Model):
    __tablename__ = 'invoices'
    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(50), unique=True)
    client_name = db.Column(db.String(150), default='')
    client_email = db.Column(db.String(150), default='')
    client_phone = db.Column(db.String(50), default='')
    project = db.Column(db.String(200), default='')
    items = db.Column(db.Text, default='[]')
    subtotal = db.Column(db.Float, default=0)
    tax = db.Column(db.Float, default=0)
    total = db.Column(db.Float, default=0)
    status = db.Column(db.String(30), default='draft')
    due_date = db.Column(db.String(20), default='')
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        try:
            items = json.loads(self.items) if self.items else []
        except Exception:
            items = []
        return {
            'id': self.id, 'invoice_no': self.invoice_no or '',
            'client_name': self.client_name or '', 'client_email': self.client_email or '',
            'client_phone': self.client_phone or '', 'project': self.project or '',
            'items': items, 'subtotal': self.subtotal or 0, 'tax': self.tax or 0,
            'total': self.total or 0, 'status': self.status or 'draft',
            'due_date': self.due_date or '', 'notes': self.notes or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class PaymentLog(db.Model):
    __tablename__ = 'payment_logs'
    id = db.Column(db.Integer, primary_key=True)
    method = db.Column(db.String(30), default='')
    amount = db.Column(db.Float, default=0)
    reference = db.Column(db.String(150), default='')
    client_name = db.Column(db.String(150), default='')
    invoice_no = db.Column(db.String(50), default='')
    status = db.Column(db.String(30), default='pending')
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'method': self.method or '', 'amount': self.amount or 0,
            'reference': self.reference or '', 'client_name': self.client_name or '',
            'invoice_no': self.invoice_no or '', 'status': self.status or 'pending',
            'notes': self.notes or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class ClientUser(db.Model):
    __tablename__ = 'client_users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), default='')
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    company = db.Column(db.String(150), default='')
    project_ids = db.Column(db.Text, default='[]')
    active = db.Column(db.Boolean, default=True)
    magic_token = db.Column(db.String(64), default='')
    magic_expires = db.Column(db.DateTime, nullable=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def to_dict(self):
        try:
            pids = json.loads(self.project_ids) if self.project_ids else []
        except Exception:
            pids = []
        return {
            'id': self.id, 'name': self.name or '', 'email': self.email,
            'company': self.company or '', 'project_ids': pids, 'active': bool(self.active)
        }



class OTPCode(db.Model):
    __tablename__ = 'otp_codes'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(10), nullable=False)
    purpose = db.Column(db.String(30), default='reset')  # reset, verify
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)


# ==================== HELPERS ====================

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def save_uploaded_file(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_name = f"{name}_{int(datetime.utcnow().timestamp())}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
        file.save(filepath)
        return f'/static/uploads/{unique_name}'
    return None



def ensure_client_user(name, email, phone=''):
    """Auto-create client portal account from contact/quote; return (client, plain_password or None)"""
    email = (email or '').strip().lower()
    if not email or '@' not in email:
        return None, None
    existing = ClientUser.query.filter_by(email=email).first()
    if existing:
        return existing, None
    import secrets
    plain = secrets.token_urlsafe(6)[:8]
    c = ClientUser(
        name=sanitize_text(name, 100) or email.split('@')[0],
        email=email,
        company='',
        project_ids='[]',
        active=True,
    )
    c.set_password(plain)
    db.session.add(c)
    db.session.commit()
    try:
        magic = issue_magic_link(c)
        send_client_welcome_email(c.name, email, plain, magic)
    except Exception as e:
        print('[welcome email]', e)
    try:
        create_owner_notification(c.name, 'created', 'client', f'Auto account for {email}')
    except Exception:
        pass
    return c, plain


def send_client_welcome_email(name, email, password, magic_url=''):
    try:
        username = app.config.get('MAIL_USERNAME')
        mail_pass = app.config.get('MAIL_PASSWORD')
        sender = app.config.get('MAIL_DEFAULT_SENDER') or username
        if not username or not mail_pass:
            return False
        portal = public_base_url() + '/portal'
        msg = MIMEMultipart('alternative')
        msg['From'] = sender
        msg['To'] = email
        msg['Subject'] = 'BAM Studio – Open your Client Portal'
        text_body = (
            'Hi ' + str(name) + ',\n\n'
            'Thank you for contacting BAM Studio.\n'
            'Your client portal is ready.\n\n'
            'ONE-CLICK LOGIN (valid 7 days):\n' + (magic_url or portal) + '\n\n'
            'Or login manually:\n'
            'Portal: ' + portal + '\n'
            'Email: ' + email + '\n'
            'Password: ' + password + '\n\n'
            '— BAM Studio\n'
        )
        html_body = (
            '<div style="font-family:system-ui,sans-serif;max-width:520px;margin:0 auto;padding:24px">'
            '<h2 style="color:#6c5ce7">BAM Studio</h2>'
            '<p>Hi <strong>' + str(name) + '</strong>,</p>'
            '<p>Thank you for contacting us. Your <strong>client portal</strong> is ready.</p>'
            '<p style="margin:28px 0">'
            '<a href="' + (magic_url or portal) + '" style="background:linear-gradient(135deg,#6c5ce7,#00cec9);color:#fff;'
            'padding:14px 28px;border-radius:50px;text-decoration:none;font-weight:600;display:inline-block">'
            'Open Client Portal</a></p>'
            '<p style="color:#666;font-size:14px">Or login at <a href="' + portal + '">' + portal + '</a><br>'
            'Email: ' + email + '<br>Temporary password: <code>' + password + '</code></p>'
            '<p style="color:#999;font-size:12px">— BAM Studio · Nepal Time</p></div>'
        )
        msg.attach(MIMEText(text_body, 'plain', 'utf-8'))
        msg.attach(MIMEText(html_body, 'html', 'utf-8'))
        with smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT']) as server:
            server.starttls()
            server.login(username, mail_pass)
            server.sendmail(sender, email, msg.as_string())
        return True
    except Exception as e:
        print('[welcome mail error]', e)
        return False


def send_otp_email(email, code):
    try:
        username = app.config.get('MAIL_USERNAME')
        mail_pass = app.config.get('MAIL_PASSWORD')
        sender = app.config.get('MAIL_DEFAULT_SENDER') or username
        if not username or not mail_pass:
            return False
        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = email
        msg['Subject'] = 'BAM Studio – Password Reset OTP'
        body = f'Your OTP code is: {code}\n\nValid for 10 minutes.\nIf you did not request this, ignore this email.\n— BAM Studio'
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        with smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT']) as server:
            server.starttls()
            server.login(username, mail_pass)
            server.sendmail(sender, email, msg.as_string())
        return True
    except Exception as e:
        print('[otp mail]', e)
        return False



def public_base_url():
    base = app.config.get('PUBLIC_URL') or ''
    if not base:
        try:
            from flask import has_request_context
            if has_request_context():
                base = request.host_url.rstrip('/')
        except Exception:
            base = 'http://127.0.0.1:5000'
    return (base or 'http://127.0.0.1:5000').rstrip('/')


def issue_magic_link(client):
    """Create one-click portal login link for email"""
    import secrets
    from datetime import timedelta
    token = secrets.token_urlsafe(24)
    client.magic_token = token
    client.magic_expires = now_npt().replace(tzinfo=None) + timedelta(days=7)
    db.session.commit()
    return public_base_url() + '/portal?token=' + token


def sanitize_text(text, max_len=5000):
    if not text:
        return ''
    return str(text).strip()[:max_len]


def current_user():
    uid = session.get('user_id')
    if not uid:
        return None
    return User.query.get(uid)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated


def permission_required(perm):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not session.get('admin_logged_in'):
                return jsonify({'error': 'Unauthorized'}), 401
            role = session.get('user_role', 'helper')
            if perm not in PERMISSIONS.get(role, set()) and role != 'owner':
                return jsonify({'error': 'Access denied for your role'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def log_activity(action, target, detail=''):
    try:
        user = current_user()
        uname = (user.full_name if user else None) or session.get('user_name') or session.get('admin_username') or 'System'
        role = (user.role if user else None) or session.get('user_role') or ''
        act = Activity(
            user_id=user.id if user else None,
            user_name=uname,
            action=action,
            target=target,
            detail=detail
        )
        db.session.add(act)
        db.session.commit()
        # In-app + email notify Argon when someone else makes a change
        if action in ('created', 'updated', 'deleted') and target not in ('activity', 'system'):
            if role != 'owner' and 'argon' not in uname.lower() and uname.lower() != 'admin':
                create_owner_notification(uname, action, target, detail)
                notify_argon(action, target, detail, uname)
    except Exception as e:
        print(f'[Activity log error] {e}')
        db.session.rollback()


def create_owner_notification(from_user, action, target, detail):
    try:
        title = f'{from_user} — {action} {target}'
        n = Notification(
            for_role='owner',
            from_user=from_user,
            title=title,
            body=detail or f'{action} on {target}',
            target=target,
            is_read=False
        )
        db.session.add(n)
        db.session.commit()
    except Exception as e:
        print(f'[Notification error] {e}')
        db.session.rollback()


def notify_argon(action, target, detail, by_user):
    try:
        receiver = app.config.get('MAIL_RECEIVER') or app.config.get('MAIL_USERNAME')
        sender = app.config.get('MAIL_DEFAULT_SENDER') or app.config.get('MAIL_USERNAME')
        username = app.config.get('MAIL_USERNAME')
        password = app.config.get('MAIL_PASSWORD')
        if not username or not password:
            return
        # Don't email Argon about his own actions
        if by_user and 'argon' in by_user.lower():
            return
        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = receiver
        msg['Subject'] = f'BAM Studio – {action.title()} {target} by {by_user}'
        body = f"""Team activity update:

User: {by_user}
Action: {action}
Target: {target}
Detail: {detail}

Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        with smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT']) as server:
            server.starttls()
            server.login(username, password)
            server.sendmail(sender, receiver, msg.as_string())
    except Exception as e:
        print(f'[Notify Argon error] {e}')


def send_contact_email(name, email, phone, message):
    receiver = app.config.get('MAIL_RECEIVER') or app.config.get('MAIL_USERNAME')
    sender = app.config.get('MAIL_DEFAULT_SENDER') or app.config.get('MAIL_USERNAME')
    username = app.config.get('MAIL_USERNAME')
    password = app.config.get('MAIL_PASSWORD')
    if not username or not password:
        print('[Email Error] MAIL_USERNAME or MAIL_PASSWORD not set')
        return False
    if not receiver:
        print('[Email Error] No MAIL_RECEIVER')
        return False
    msg = MIMEMultipart()
    msg['From'] = sender
    msg['To'] = receiver
    msg['Subject'] = 'BAM Studio – New Contact from ' + str(name)
    msg['Reply-To'] = email
    body = (
        'New contact message on BAM Studio\n\n'
        'Name: ' + str(name) + '\n'
        'Email: ' + str(email) + '\n'
        'Phone: ' + str(phone or 'N/A') + '\n\n'
        'Message:\n' + str(message) + '\n\n'
        '---\nReply directly to respond.\n'
        'Time (NPT): ' + npt_str() + '\n'
    )
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    # Try TLS 587 then SSL 465
    try:
        with smtplib.SMTP(app.config['MAIL_SERVER'], int(app.config.get('MAIL_PORT') or 587), timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(username, password)
            server.sendmail(sender, [receiver], msg.as_string())
        print('[Email] Contact mail sent to', receiver)
        return True
    except Exception as e1:
        print('[Email TLS Error]', e1)
        try:
            with smtplib.SMTP_SSL(app.config['MAIL_SERVER'], 465, timeout=20) as server:
                server.login(username, password)
                server.sendmail(sender, [receiver], msg.as_string())
            print('[Email] Contact mail sent via SSL 465 to', receiver)
            return True
        except Exception as e2:
            print('[Email SSL Error]', e2)
            return False

def resolve_assignee_email(assigned_to):
    """Find email for assigned person from Team by name (case-insensitive)."""
    if not assigned_to:
        return None
    name = assigned_to.strip()
    m = Team.query.filter(db.func.lower(Team.name) == name.lower()).first()
    if m and m.email:
        return m.email.strip()
    for t in Team.query.all():
        if t.name and t.name.lower() == name.lower() and t.email:
            return t.email.strip()
    return None


def send_notification_email(to_emails, subject, body):
    """Send plain notification to list of emails (deduped). Always includes admin receiver."""
    username = app.config.get('MAIL_USERNAME')
    mail_pass = app.config.get('MAIL_PASSWORD')
    sender = app.config.get('MAIL_DEFAULT_SENDER') or username
    receiver = app.config.get('MAIL_RECEIVER') or username
    if not username or not mail_pass:
        print('[Email] MAIL not configured')
        return False
    emails = set()
    for e in (to_emails or []):
        if e and '@' in str(e):
            emails.add(str(e).strip().lower())
    if receiver:
        emails.add(receiver.strip().lower())
    if not emails:
        return False
    try:
        import smtplib
        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = ', '.join(emails)
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        try:
            server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
            server.starttls()
            server.login(username, mail_pass)
            server.sendmail(sender, list(emails), msg.as_string())
            server.quit()
            print('[Email] Notification sent to', emails)
            return True
        except Exception as e1:
            print('[Email TLS]', e1)
            try:
                server = smtplib.SMTP_SSL(app.config['MAIL_SERVER'], 465)
                server.login(username, mail_pass)
                server.sendmail(sender, list(emails), msg.as_string())
                server.quit()
                print('[Email] Notification sent via SSL to', emails)
                return True
            except Exception as e2:
                print('[Email SSL]', e2)
                return False
    except Exception as e:
        print('[Email]', e)
        return False


def notify_ticket_change(ticket, action='updated', by_user=''):
    """Email assigned person + admin on every ticket change."""
    assignee_email = resolve_assignee_email(ticket.assigned_to)
    subject = f'[BAM Studio] Ticket {action}: {ticket.subject}'
    body = (
        f'Ticket {action}\n\n'
        f'Subject: {ticket.subject}\n'
        f'Status: {ticket.status}\n'
        f'Priority: {ticket.priority}\n'
        f'Client: {ticket.client_name} ({ticket.client_email})\n'
        f'Assigned to: {ticket.assigned_to or "-"}\n'
        f'Description:\n{ticket.description or "-"}\n\n'
        f'By: {by_user or "system"}\n'
        f'- BAM Studio Admin\n'
    )
    recipients = []
    if assignee_email:
        recipients.append(assignee_email)
    send_notification_email(recipients, subject, body)


def notify_lead_change(lead, action='updated', by_user=''):
    """Email assigned person + admin on lead update. Full details when won."""
    assignee_email = resolve_assignee_email(lead.assigned_to)
    subject = f'[BAM Studio] Lead {action}: {lead.name or "(no name)"} ({lead.status})'
    extra = ''
    if (lead.status or '').lower() == 'won':
        extra = (
            f'\n=== WON DEAL DETAILS ===\n'
            f'Deal Amount: Rs {lead.deal_amount or 0}\n'
            f'Project Timeline: {lead.project_timeline or "-"}\n'
            f'Project Deadline: {lead.project_deadline or "-"}\n'
        )
        subject = f'[BAM Studio] Lead WON: {lead.name or "(no name)"} - Rs {lead.deal_amount or 0}'
    body = (
        f'Lead {action}\n\n'
        f'Name: {lead.name}\n'
        f'Email: {lead.email}\n'
        f'Phone: {lead.phone}\n'
        f'Source: {lead.source}\n'
        f'Status: {lead.status}\n'
        f'Assigned to: {lead.assigned_to or "-"}\n'
        f'Notes: {lead.notes or "-"}\n'
        f'{extra}\n'
        f'By: {by_user or "system"}\n'
        f'- BAM Studio Admin\n'
    )
    recipients = []
    if assignee_email:
        recipients.append(assignee_email)
    send_notification_email(recipients, subject, body)




# ==================== SEED ====================

def sync_lead_won_to_finance(lead, by_user=''):
    """When lead is marked won with deal_amount > 0, auto-add income in Finance (once)."""
    if not lead or (lead.status or '').lower() != 'won':
        return None
    amount = float(lead.deal_amount or 0)
    if amount <= 0:
        return None
    # Avoid duplicate: same lead id marker in description
    marker = f'[Lead #{lead.id}]'
    existing = FinanceEntry.query.filter(
        FinanceEntry.entry_type == 'income',
        FinanceEntry.description.contains(marker)
    ).first()
    if existing:
        # Update amount/source if changed
        existing.amount = amount
        existing.source = lead.name or existing.source
        existing.description = (
            f'{marker} Deal closed — {lead.name or "Lead"} | '
            f'Timeline: {lead.project_timeline or "-"} | '
            f'Deadline: {lead.project_deadline or "-"} | '
            f'By: {by_user or "system"}'
        )
        db.session.commit()
        return existing
    u = current_user()
    uname = (u.full_name or u.username) if u else (by_user or 'admin')
    row = FinanceEntry(
        user_name=uname,
        date=npt_date() if 'npt_date' in dir() else datetime.utcnow().strftime('%Y-%m-%d'),
        entry_type='income',
        amount=amount,
        category='project',
        source=lead.name or lead.email or 'Won lead',
        description=(
            f'{marker} Deal closed — {lead.name or "Lead"} | '
            f'Timeline: {lead.project_timeline or "-"} | '
            f'Deadline: {lead.project_deadline or "-"} | '
            f'By: {by_user or uname}'
        ),
        payment_status='paid',
        created_at=now_npt().replace(tzinfo=None) if 'now_npt' in dir() else datetime.utcnow(),
    )
    db.session.add(row)
    db.session.commit()
    try:
        log_activity('created', 'finance', f'income from won lead #{lead.id}: Rs {amount}')
    except Exception:
        pass
    return row



def seed_database():
    with app.app_context():
        db.create_all()
        # lightweight migrate for new columns
        try:
            with db.engine.connect() as conn:
                cols = [r[1] for r in conn.exec_driver_sql('PRAGMA table_info(client_users)').fetchall()]
                if 'magic_token' not in cols:
                    conn.exec_driver_sql("ALTER TABLE client_users ADD COLUMN magic_token VARCHAR(64) DEFAULT ''")
                    conn.commit()
                if 'magic_expires' not in cols:
                    conn.exec_driver_sql('ALTER TABLE client_users ADD COLUMN magic_expires DATETIME')
                    conn.commit()
                # settings backgrounds
                try:
                    scols = [r[1] for r in conn.exec_driver_sql('PRAGMA table_info(settings)').fetchall()]
                    if 'hero_bg' not in scols:
                        conn.exec_driver_sql("ALTER TABLE settings ADD COLUMN hero_bg VARCHAR(500) DEFAULT ''")
                        conn.commit()
                    if 'site_bg' not in scols:
                        conn.exec_driver_sql("ALTER TABLE settings ADD COLUMN site_bg VARCHAR(500) DEFAULT ''")
                        conn.commit()
                except Exception as se:
                    print('[migrate settings]', se)
                # team email
                try:
                    tcols = [r[1] for r in conn.exec_driver_sql('PRAGMA table_info(team)').fetchall()]
                    if 'email' not in tcols:
                        conn.exec_driver_sql("ALTER TABLE team ADD COLUMN email VARCHAR(150) DEFAULT ''")
                        conn.commit()
                        print('[migrate] added team.email')
                except Exception as te:
                    print('[migrate team]', te)
                # lead won fields
                try:
                    lcols = [r[1] for r in conn.exec_driver_sql('PRAGMA table_info(leads)').fetchall()]
                    if 'deal_amount' not in lcols:
                        conn.exec_driver_sql("ALTER TABLE leads ADD COLUMN deal_amount FLOAT DEFAULT 0")
                        conn.commit()
                    if 'project_deadline' not in lcols:
                        conn.exec_driver_sql("ALTER TABLE leads ADD COLUMN project_deadline VARCHAR(50) DEFAULT ''")
                        conn.commit()
                    if 'project_timeline' not in lcols:
                        conn.exec_driver_sql("ALTER TABLE leads ADD COLUMN project_timeline VARCHAR(100) DEFAULT ''")
                        conn.commit()
                        print('[migrate] added lead won fields')
                except Exception as le:
                    print('[migrate leads]', le)
        except Exception as e:
            print('[migrate]', e)

        # Team first (for team_id links)
        if Team.query.count() == 0:
            team_data = [
                {
                    'name': 'Argon Bhujel',
                    'position': 'Developer & Designer of Website',
                    'description': 'Founder / Website Developer and Designer. Passionate about creating beautiful and functional digital experiences.',
                    'image': 'https://i.ibb.co/xKftJsxy/argonb.jpg',
                    'email': 'argonbhujel1@gmail.com',
                    'social_links': json.dumps({'linkedin': '#', 'github': '#', 'twitter': '#'})
                },
                {
                    'name': 'Manzil Bhujel',
                    'position': 'Developer',
                    'description': 'Website Frontend Developer. Specializes in modern responsive interfaces and smooth user experiences.',
                    'image': '',
                    'email': '',
                    'social_links': json.dumps({'linkedin': '#', 'github': '#'})
                },
                {
                    'name': 'Bashu Chhetri',
                    'position': 'Marketing Manager & Finance Manager',
                    'description': 'Handles Marketing Strategy and Finance Management. Ensures growth and sustainable business operations.',
                    'image': 'https://i.ibb.co/ksJrd078/bashu.jpg',
                    'email': '',
                    'social_links': json.dumps({'linkedin': '#', 'facebook': '#'})
                },
                {
                    'name': 'Sagar Dulal',
                    'position': 'Marketing Helper',
                    'description': 'Marketing Support Team Member. Assists in campaigns, content and client outreach.',
                    'image': '',
                    'email': '',
                    'social_links': json.dumps({'instagram': '#', 'facebook': '#'})
                }
            ]
            for t in team_data:
                db.session.add(Team(**t))
            db.session.commit()

        # Users with roles
        # Argon = owner (full), also login as admin
        users_seed = [
            {'username': 'admin', 'password': 'admin123', 'full_name': 'Argon Bhujel', 'role': 'owner', 'team_name': 'Argon Bhujel'},
            {'username': 'argon', 'password': 'argon123', 'full_name': 'Argon Bhujel', 'role': 'owner', 'team_name': 'Argon Bhujel'},
            {'username': 'manzil', 'password': 'manzil123', 'full_name': 'Manzil Bhujel', 'role': 'developer', 'team_name': 'Manzil Bhujel'},
            {'username': 'bashu', 'password': 'bashu123', 'full_name': 'Bashu Chhetri', 'role': 'marketing', 'team_name': 'Bashu Chhetri'},
            {'username': 'sagar', 'password': 'sagar123', 'full_name': 'Sagar Dulal', 'role': 'helper', 'team_name': 'Sagar Dulal'},
        ]
        for u in users_seed:
            if not User.query.filter_by(username=u['username']).first():
                team = Team.query.filter_by(name=u['team_name']).first()
                user = User(
                    username=u['username'],
                    full_name=u['full_name'],
                    role=u['role'],
                    team_id=team.id if team else None
                )
                user.set_password(u['password'])
                db.session.add(user)

        if not Settings.query.first():
            settings = Settings(
                company_name='BAM Studio',
                tagline='Build. Art. Motion',
                hero_text='Building Digital Experiences Through Creativity and Technology',
                about_text='BAM Studio is a creative website design and development studio that helps businesses create modern, responsive and powerful digital experiences through technology, creativity and innovation.',
                contact=json.dumps({
                    'email': 'hello@bamstudio.com',
                    'phone': '+977-9800000000',
                    'address': 'Kathmandu, Nepal',
                    'whatsapp': '+9779800000000'
                }),
                social_links=json.dumps({
                    'facebook': 'https://facebook.com',
                    'instagram': 'https://instagram.com',
                    'linkedin': 'https://linkedin.com',
                    'twitter': 'https://twitter.com',
                    'github': 'https://github.com'
                })
            )
            db.session.add(settings)

        if Service.query.count() == 0:
            for s in [
                {'title': 'Website Design', 'description': 'Business Websites, Portfolio Websites, Hotel Websites, Restaurant Websites, Landing Pages.', 'icon': 'bi-palette'},
                {'title': 'Web Development', 'description': 'Full Stack Development, Web Applications, Management Systems, Database Applications.', 'icon': 'bi-code-slash'},
                {'title': 'UI/UX Design', 'description': 'Modern Interface Design, Responsive Design, User Experience Design.', 'icon': 'bi-phone'},
                {'title': 'Digital Marketing', 'description': 'Social Media Marketing, SEO, Brand Promotion.', 'icon': 'bi-graph-up-arrow'},
            ]:
                db.session.add(Service(**s))

        if Project.query.count() == 0:
            for p in [
                {
                    'title': 'Hotel Grand Garden',
                    'description': 'Complete hotel website for Hotel Grand Garden, Urlabari — rooms, restaurant, seminar hall, outdoor events and online booking enquiry system.',
                    'category': 'Hotel Website',
                    'technology': 'HTML, CSS, JavaScript, Bootstrap',
                    'image': 'https://images.unsplash.com/photo-1566073771259-6a8506099945?w=800&q=80',
                    'link': 'https://hotelgrand.com.np'
                },
                {
                    'title': 'Restaurant Management System',
                    'description': 'Full restaurant management platform with menu, online ordering, table booking, admin dashboard and delivery management.',
                    'category': 'Web Application',
                    'technology': 'Python, Flask, SQLite, Bootstrap',
                    'image': 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800&q=80',
                    'link': 'https://restaurant-management-9so1.onrender.com'
                },
                {
                    'title': 'More Projects Coming Soon',
                    'description': 'We are working on exciting new websites and web applications. Stay tuned for more case studies from BAM Studio.',
                    'category': 'Coming Soon',
                    'technology': 'Design, Development',
                    'image': 'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=800&q=80',
                    'link': '#'
                }
            ]:
                db.session.add(Project(**p))

        if Testimonial.query.count() == 0:
            for t in [
                {'name': 'Rajesh Sharma', 'review': 'BAM Studio delivered an outstanding website for our business. Professional, fast and creative.', 'rating': 5},
                {'name': 'Priya Thapa', 'review': 'The team understood our vision perfectly and built a beautiful, modern site.', 'rating': 5},
                {'name': 'Anil Gurung', 'review': 'Excellent communication and top-quality work. Our web app runs smoothly.', 'rating': 5},
            ]:
                db.session.add(Testimonial(**t))


        if FAQ.query.count() == 0:
            for i, (q, a) in enumerate([
                ('How long does a website project take?', 'Typically 2–6 weeks depending on scope and content readiness.'),
                ('Do you provide hosting and domain?', 'Yes, we can set up domain, hosting and ongoing maintenance packages.'),
                ('Can you redesign my existing website?', 'Absolutely. We audit, redesign and migrate with minimal downtime.'),
                ('What is your payment process?', 'Usually 40% advance, 40% on design approval, 20% on launch.'),
            ]):
                db.session.add(FAQ(question=q, answer=a, sort_order=i))

        if PricingPackage.query.count() == 0:
            db.session.add(PricingPackage(name='Starter', price='Rs 25,000+', description='Small business brochure site', features='Up to 5 pages\nResponsive design\nContact form\nBasic SEO', sort_order=1))
            db.session.add(PricingPackage(name='Professional', price='Rs 60,000+', description='Full business website', features='Up to 12 pages\nCMS admin\nBlog\nSEO setup\n1 month support', highlighted=True, sort_order=2))
            db.session.add(PricingPackage(name='Custom', price='Get Quote', description='Web apps & complex systems', features='Custom features\nFull stack development\nIntegrations\nPriority support', sort_order=3))

        if BlogPost.query.count() == 0:
            db.session.add(BlogPost(
                title='Why Every Business Needs a Modern Website in 2026',
                slug='modern-website-2026',
                excerpt='A clear online presence builds trust and brings enquiries.',
                content='In Nepal and worldwide, customers search online before they buy. A fast, mobile-friendly website is no longer optional — it is your digital office.\n\nBAM Studio helps you launch professional sites that convert visitors into clients.',
                author='Argon Bhujel', status='published',
                created_at=now_npt().replace(tzinfo=None), updated_at=now_npt().replace(tzinfo=None)
            ))

        db.session.commit()


# ==================== PUBLIC PAGES (multi-page) ====================

def _read_html(name):
    path = os.path.join(os.path.dirname(__file__), name)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


@app.route('/')
@app.route('/home')
@app.route('/about')
@app.route('/services')
@app.route('/team')
@app.route('/portfolio')
@app.route('/contact')
@app.route('/blog')
@app.route('/pricing')
@app.route('/faq')
@app.route('/privacy')
@app.route('/quote')
def public_pages():
    return _read_html('index.html')

@app.errorhandler(404)
def not_found(e):
    # SPA-style: still serve site for unknown paths that look like pages
    path = request.path or ''
    if path.startswith('/api') or path.startswith('/static') or path.startswith('/admin'):
        return jsonify({'error': 'Not found'}), 404
    return _read_html('index.html'), 404



@app.route('/admin')
@app.route('/admin/')
def admin_page():
    return _read_html('admin.html')


@app.route('/robots.txt')
def robots():
    return 'User-agent: *\nAllow: /\nSitemap: /sitemap.xml\n', 200, {'Content-Type': 'text/plain'}


@app.route('/sitemap.xml')
def sitemap():
    pages = ['/', '/about', '/services', '/team', '/portfolio', '/contact']
    urls = '\n'.join(f'  <url><loc>{p}</loc><changefreq>weekly</changefreq></url>' for p in pages)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>', 200, {'Content-Type': 'application/xml'}


# ==================== PUBLIC APIs ====================

@app.route('/api/team', methods=['GET'])
def get_team():
    return jsonify([m.to_dict() for m in Team.query.order_by(Team.id).all()])


@app.route('/api/projects', methods=['GET'])
def get_projects():
    return jsonify([p.to_dict() for p in Project.query.order_by(Project.id.desc()).all()])


@app.route('/api/services', methods=['GET'])
def get_services():
    return jsonify([s.to_dict() for s in Service.query.order_by(Service.id).all()])


@app.route('/api/testimonials', methods=['GET'])
def get_testimonials():
    return jsonify([t.to_dict() for t in Testimonial.query.order_by(Testimonial.id.desc()).all()])


@app.route('/api/settings', methods=['GET'])
def get_settings():
    s = Settings.query.first()
    return jsonify(s.to_dict() if s else {})


@app.route('/api/contact', methods=['POST'])
def contact():
    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get('name'), 100)
    email = sanitize_text(data.get('email'), 150)
    phone = sanitize_text(data.get('phone'), 50)
    message = sanitize_text(data.get('message'), 5000)
    if not name or not email or not message:
        return jsonify({'error': 'Name, email and message are required'}), 400
    msg = Message(name=name, email=email, phone=phone, message=message)
    db.session.add(msg)
    db.session.commit()
    mail_ok = False
    try:
        mail_ok = bool(send_contact_email(name, email, phone, message))
    except Exception as e:
        print('[contact mail]', e)
        mail_ok = False
    client_msg = ''
    try:
        _, plain = ensure_client_user(name, email, phone)
        if plain:
            client_msg = ' A client portal account was created — check your email for login.'
    except Exception as e:
        print('[auto client contact]', e)
    try:
        act = Activity(user_name='Visitor', action='created', target='message',
                       detail='Contact from ' + name + (' (email OK)' if mail_ok else ' (email FAILED)'))
        db.session.add(act)
        db.session.commit()
        create_owner_notification('Visitor', 'created', 'message', 'New contact from ' + name + ' (' + email + ')')
    except Exception as e:
        print('[Contact notify]', e)
    msg_out = 'Message received!' + client_msg
    if not mail_ok:
        msg_out += ' (Saved — admin email delivery pending/check mail settings)'
    return jsonify({'success': True, 'message': msg_out, 'email_sent': mail_ok})


# ==================== AUTH ====================

@app.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    user = User.query.filter_by(username=username, active=True).first()
    if user and user.check_password(password):
        session.permanent = True
        session['admin_logged_in'] = True
        session['admin_username'] = user.username
        session['user_id'] = user.id
        session['user_role'] = user.role
        session['user_name'] = user.full_name or user.username
        log_activity('login', 'system', f'{user.full_name or user.username} logged in')
        return jsonify({'success': True, 'user': user.to_dict()})
    return jsonify({'error': 'Invalid username or password'}), 401


@app.route('/admin/logout', methods=['POST'])
@login_required
def admin_logout():
    log_activity('logout', 'system', 'Logged out')
    session.clear()
    return jsonify({'success': True})


@app.route('/admin/check', methods=['GET'])
def admin_check():
    if session.get('admin_logged_in'):
        user = current_user()
        if user:
            return jsonify({'logged_in': True, 'user': user.to_dict()})
        return jsonify({
            'logged_in': True,
            'user': {
                'username': session.get('admin_username'),
                'full_name': session.get('user_name'),
                'role': session.get('user_role', 'helper'),
                'permissions': list(PERMISSIONS.get(session.get('user_role', 'helper'), set()))
            }
        })
    return jsonify({'logged_in': False})


@app.route('/api/admin/stats', methods=['GET'])
@login_required
def admin_stats():
    return jsonify({
        'team': Team.query.count(),
        'projects': Project.query.count(),
        'services': Service.query.count(),
        'messages': Message.query.count(),
        'testimonials': Testimonial.query.count(),
        'activities': Activity.query.count(),
        'marketing': MarketingLog.query.count(),
        'finance': FinanceEntry.query.count(),
        'devtools': DevTask.query.count(),
    })


@app.route('/api/activity', methods=['GET'])
@login_required
def get_activity():
    limit = request.args.get('limit', 50, type=int)
    acts = Activity.query.order_by(Activity.created_at.desc()).limit(min(limit, 100)).all()
    return jsonify([a.to_dict() for a in acts])


# ==================== TEAM CRUD ====================

@app.route('/api/team/add', methods=['POST'])
@permission_required('team')
def team_add():
    name = sanitize_text(request.form.get('name'), 100)
    position = sanitize_text(request.form.get('position'), 150)
    description = sanitize_text(request.form.get('description'), 2000)
    email = sanitize_text(request.form.get('email'), 150)
    social_links = request.form.get('social_links', '{}')
    if not name or not position:
        return jsonify({'error': 'Name and position are required'}), 400
    image_url = request.form.get('image', '')
    if 'image_file' in request.files:
        f = request.files['image_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                image_url = saved
    member = Team(name=name, position=position, description=description, image=image_url, email=email, social_links=social_links)
    db.session.add(member)
    db.session.commit()
    log_activity('created', 'team', f'Added team member: {name}')
    return jsonify({'success': True, 'member': member.to_dict()})


@app.route('/api/team/update/<int:id>', methods=['PUT', 'POST'])
@permission_required('team')
def team_update(id):
    member = Team.query.get_or_404(id)
    name = sanitize_text(request.form.get('name'), 100)
    position = sanitize_text(request.form.get('position'), 150)
    description = sanitize_text(request.form.get('description'), 2000)
    email = sanitize_text(request.form.get('email'), 150)
    social_links = request.form.get('social_links', member.social_links)
    if name:
        member.name = name
    if position:
        member.position = position
    member.description = description
    if email is not None:
        member.email = email
    member.social_links = social_links
    if 'image_file' in request.files:
        f = request.files['image_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                member.image = saved
    elif request.form.get('image') is not None:
        member.image = request.form.get('image', '')
    db.session.commit()
    log_activity('updated', 'team', f'Updated team member: {member.name}')
    return jsonify({'success': True, 'member': member.to_dict()})


@app.route('/api/team/delete/<int:id>', methods=['DELETE', 'POST'])
@permission_required('team')
def team_delete(id):
    member = Team.query.get_or_404(id)
    name = member.name
    db.session.delete(member)
    db.session.commit()
    log_activity('deleted', 'team', f'Deleted team member: {name}')
    return jsonify({'success': True})


# ==================== PROJECT CRUD ====================

@app.route('/api/project/add', methods=['POST'])
@permission_required('projects')
def project_add():
    title = sanitize_text(request.form.get('title'), 200)
    description = sanitize_text(request.form.get('description'), 3000)
    category = sanitize_text(request.form.get('category'), 100)
    technology = sanitize_text(request.form.get('technology'), 300)
    link = sanitize_text(request.form.get('link'), 500)
    if not title:
        return jsonify({'error': 'Title is required'}), 400
    image_url = request.form.get('image', '')
    if 'image_file' in request.files:
        f = request.files['image_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                image_url = saved
    project = Project(title=title, description=description, category=category, technology=technology, image=image_url, link=link)
    db.session.add(project)
    db.session.commit()
    log_activity('created', 'project', f'Added project: {title}')
    return jsonify({'success': True, 'project': project.to_dict()})


@app.route('/api/project/update/<int:id>', methods=['PUT', 'POST'])
@permission_required('projects')
def project_update(id):
    project = Project.query.get_or_404(id)
    title = sanitize_text(request.form.get('title'), 200)
    if title:
        project.title = title
    project.description = sanitize_text(request.form.get('description'), 3000)
    project.category = sanitize_text(request.form.get('category'), 100)
    project.technology = sanitize_text(request.form.get('technology'), 300)
    project.link = sanitize_text(request.form.get('link'), 500)
    if 'image_file' in request.files:
        f = request.files['image_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                project.image = saved
    elif request.form.get('image') is not None:
        project.image = request.form.get('image', '')
    db.session.commit()
    log_activity('updated', 'project', f'Updated project: {project.title}')
    return jsonify({'success': True, 'project': project.to_dict()})


@app.route('/api/project/delete/<int:id>', methods=['DELETE', 'POST'])
@permission_required('projects')
def project_delete(id):
    project = Project.query.get_or_404(id)
    title = project.title
    db.session.delete(project)
    db.session.commit()
    log_activity('deleted', 'project', f'Deleted project: {title}')
    return jsonify({'success': True})


# ==================== SERVICE CRUD ====================

@app.route('/api/service/add', methods=['POST'])
@permission_required('services')
def service_add():
    data = request.get_json(silent=True) or request.form
    title = sanitize_text(data.get('title'), 150)
    description = sanitize_text(data.get('description'), 2000)
    icon = sanitize_text(data.get('icon'), 100) or 'bi-code-slash'
    if not title:
        return jsonify({'error': 'Title is required'}), 400
    service = Service(title=title, description=description, icon=icon)
    db.session.add(service)
    db.session.commit()
    log_activity('created', 'service', f'Added service: {title}')
    return jsonify({'success': True, 'service': service.to_dict()})


@app.route('/api/service/update/<int:id>', methods=['PUT', 'POST'])
@permission_required('services')
def service_update(id):
    service = Service.query.get_or_404(id)
    data = request.get_json(silent=True) or request.form
    title = sanitize_text(data.get('title'), 150)
    if title:
        service.title = title
    service.description = sanitize_text(data.get('description'), 2000)
    icon = sanitize_text(data.get('icon'), 100)
    if icon:
        service.icon = icon
    db.session.commit()
    log_activity('updated', 'service', f'Updated service: {service.title}')
    return jsonify({'success': True, 'service': service.to_dict()})


@app.route('/api/service/delete/<int:id>', methods=['DELETE', 'POST'])
@permission_required('services')
def service_delete(id):
    service = Service.query.get_or_404(id)
    title = service.title
    db.session.delete(service)
    db.session.commit()
    log_activity('deleted', 'service', f'Deleted service: {title}')
    return jsonify({'success': True})


# ==================== TESTIMONIAL CRUD ====================

@app.route('/api/testimonial/add', methods=['POST'])
@permission_required('testimonials')
def testimonial_add():
    name = sanitize_text(request.form.get('name'), 100)
    review = sanitize_text(request.form.get('review'), 2000)
    try:
        rating = max(1, min(5, int(request.form.get('rating', 5))))
    except Exception:
        rating = 5
    if not name or not review:
        return jsonify({'error': 'Name and review are required'}), 400
    image_url = request.form.get('image', '')
    if 'image_file' in request.files:
        f = request.files['image_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                image_url = saved
    t = Testimonial(name=name, review=review, rating=rating, image=image_url)
    db.session.add(t)
    db.session.commit()
    log_activity('created', 'testimonial', f'Added review by {name}')
    return jsonify({'success': True, 'testimonial': t.to_dict()})


@app.route('/api/testimonial/update/<int:id>', methods=['PUT', 'POST'])
@permission_required('testimonials')
def testimonial_update(id):
    t = Testimonial.query.get_or_404(id)
    name = sanitize_text(request.form.get('name'), 100)
    if name:
        t.name = name
    t.review = sanitize_text(request.form.get('review'), 2000)
    try:
        t.rating = max(1, min(5, int(request.form.get('rating', t.rating))))
    except Exception:
        pass
    if 'image_file' in request.files:
        f = request.files['image_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                t.image = saved
    elif request.form.get('image') is not None:
        t.image = request.form.get('image', '')
    db.session.commit()
    log_activity('updated', 'testimonial', f'Updated review by {t.name}')
    return jsonify({'success': True, 'testimonial': t.to_dict()})


@app.route('/api/testimonial/delete/<int:id>', methods=['DELETE', 'POST'])
@permission_required('testimonials')
def testimonial_delete(id):
    t = Testimonial.query.get_or_404(id)
    name = t.name
    db.session.delete(t)
    db.session.commit()
    log_activity('deleted', 'testimonial', f'Deleted review by {name}')
    return jsonify({'success': True})


# ==================== MESSAGES ====================

@app.route('/api/messages', methods=['GET'])
@permission_required('messages')
def get_messages():
    return jsonify([m.to_dict() for m in Message.query.order_by(Message.date.desc()).all()])


@app.route('/api/message/delete/<int:id>', methods=['DELETE', 'POST'])
@permission_required('messages')
def message_delete(id):
    msg = Message.query.get_or_404(id)
    name = msg.name
    db.session.delete(msg)
    db.session.commit()
    log_activity('deleted', 'message', f'Deleted message from {name}')
    return jsonify({'success': True})


# ==================== SETTINGS ====================

@app.route('/api/settings/update', methods=['POST', 'PUT'])
@login_required
def settings_update():
    # Only owner/admin can change site appearance & settings
    if session.get('user_role') not in ('owner', None) and session.get('admin_username') != 'admin':
        # allow username admin as full
        role = session.get('user_role')
        if role != 'owner':
            return jsonify({'error': 'Only admin/owner can update settings'}), 403
    s = Settings.query.first()
    if not s:
        s = Settings()
        db.session.add(s)
    s.company_name = sanitize_text(request.form.get('company_name'), 100) or s.company_name
    s.tagline = sanitize_text(request.form.get('tagline'), 200) or s.tagline
    s.hero_text = sanitize_text(request.form.get('hero_text'), 500) or s.hero_text
    s.about_text = sanitize_text(request.form.get('about_text'), 5000) or s.about_text
    if request.form.get('contact'):
        s.contact = request.form.get('contact')
    if request.form.get('social_links'):
        s.social_links = request.form.get('social_links')
    if 'logo_file' in request.files:
        f = request.files['logo_file']
        if f and f.filename:
            saved = save_uploaded_file(f)
            if saved:
                s.logo = saved
    elif request.form.get('logo') is not None:
        s.logo = request.form.get('logo', '')
    # Background images (admin only) — support clear
    if request.form.get('clear_hero_bg') in ('1', 'true', 'yes'):
        s.hero_bg = ''
    elif 'hero_bg_file' in request.files and request.files['hero_bg_file'].filename:
        saved = save_uploaded_file(request.files['hero_bg_file'])
        if saved:
            s.hero_bg = saved
    elif 'hero_bg' in request.form:
        s.hero_bg = sanitize_text(request.form.get('hero_bg'), 500)

    if request.form.get('clear_site_bg') in ('1', 'true', 'yes'):
        s.site_bg = ''
    elif 'site_bg_file' in request.files and request.files['site_bg_file'].filename:
        saved = save_uploaded_file(request.files['site_bg_file'])
        if saved:
            s.site_bg = saved
    elif 'site_bg' in request.form:
        s.site_bg = sanitize_text(request.form.get('site_bg'), 500)

    db.session.commit()
    log_activity('updated', 'settings', 'Updated website settings')
    return jsonify({'success': True, 'settings': s.to_dict()})



# ==================== MARKETING LOGS ====================

@app.route('/api/marketing', methods=['GET'])
@permission_required('marketing')
def marketing_list():
    rows = MarketingLog.query.order_by(MarketingLog.id.desc()).all()
    return jsonify([r.to_dict() for r in rows])


@app.route('/api/marketing/add', methods=['POST'])
@permission_required('marketing')
def marketing_add():
    data = request.get_json(silent=True) or request.form
    row = MarketingLog(
        user_name=session.get('user_name') or session.get('admin_username') or '',
        date=sanitize_text(data.get('date'), 20) or datetime.utcnow().strftime('%Y-%m-%d'),
        location=sanitize_text(data.get('location'), 200),
        activity=sanitize_text(data.get('activity'), 200),
        channel=sanitize_text(data.get('channel'), 100),
        campaign=sanitize_text(data.get('campaign'), 200),
        leads=int(data.get('leads') or 0),
        notes=sanitize_text(data.get('notes'), 2000),
    )
    db.session.add(row)
    db.session.commit()
    log_activity('created', 'marketing', f"{row.activity or 'Activity'} @ {row.location or '-'} ({row.leads} leads)")
    return jsonify({'success': True, 'item': row.to_dict()})


@app.route('/api/marketing/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('marketing')
def marketing_update(id):
    row = MarketingLog.query.get_or_404(id)
    data = request.get_json(silent=True) or request.form
    if data.get('date') is not None:
        row.date = sanitize_text(data.get('date'), 20)
    if data.get('location') is not None:
        row.location = sanitize_text(data.get('location'), 200)
    if data.get('activity') is not None:
        row.activity = sanitize_text(data.get('activity'), 200)
    if data.get('channel') is not None:
        row.channel = sanitize_text(data.get('channel'), 100)
    if data.get('campaign') is not None:
        row.campaign = sanitize_text(data.get('campaign'), 200)
    if data.get('leads') is not None:
        row.leads = int(data.get('leads') or 0)
    if data.get('notes') is not None:
        row.notes = sanitize_text(data.get('notes'), 2000)
    db.session.commit()
    log_activity('updated', 'marketing', f'Updated marketing log #{id}')
    return jsonify({'success': True, 'item': row.to_dict()})


@app.route('/api/marketing/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('marketing')
def marketing_delete(id):
    row = MarketingLog.query.get_or_404(id)
    db.session.delete(row)
    db.session.commit()
    log_activity('deleted', 'marketing', f'Deleted marketing log #{id}')
    return jsonify({'success': True})


# ==================== FINANCE ====================

@app.route('/api/finance', methods=['GET'])
@permission_required('finance')
def finance_list():
    rows = FinanceEntry.query.order_by(FinanceEntry.id.desc()).all()
    income = sum(r.amount for r in rows if r.entry_type == 'income')
    expense = sum(r.amount for r in rows if r.entry_type == 'expense')
    return jsonify({
        'entries': [r.to_dict() for r in rows],
        'summary': {
            'income': round(income, 2),
            'expense': round(expense, 2),
            'balance': round(income - expense, 2)
        }
    })


@app.route('/api/finance/add', methods=['POST'])
@permission_required('finance')
def finance_add():
    data = request.get_json(silent=True) or request.form
    try:
        amount = float(data.get('amount') or 0)
    except Exception:
        amount = 0
    entry_type = sanitize_text(data.get('entry_type'), 20) or 'income'
    if entry_type not in ('income', 'expense'):
        entry_type = 'income'
    row = FinanceEntry(
        user_name=session.get('user_name') or session.get('admin_username') or '',
        date=sanitize_text(data.get('date'), 20) or datetime.utcnow().strftime('%Y-%m-%d'),
        entry_type=entry_type,
        amount=amount,
        category=sanitize_text(data.get('category'), 100),
        source=sanitize_text(data.get('source'), 200),
        description=sanitize_text(data.get('description'), 2000),
        payment_status=sanitize_text(data.get('payment_status'), 30) or 'paid',
    )
    db.session.add(row)
    db.session.commit()
    log_activity('created', 'finance', f'{entry_type}: {amount} — {row.source or row.category}')
    return jsonify({'success': True, 'item': row.to_dict()})


@app.route('/api/finance/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('finance')
def finance_update(id):
    row = FinanceEntry.query.get_or_404(id)
    data = request.get_json(silent=True) or request.form
    if data.get('date') is not None:
        row.date = sanitize_text(data.get('date'), 20)
    if data.get('entry_type') in ('income', 'expense'):
        row.entry_type = data.get('entry_type')
    if data.get('amount') is not None:
        try:
            row.amount = float(data.get('amount') or 0)
        except Exception:
            pass
    if data.get('category') is not None:
        row.category = sanitize_text(data.get('category'), 100)
    if data.get('source') is not None:
        row.source = sanitize_text(data.get('source'), 200)
    if data.get('description') is not None:
        row.description = sanitize_text(data.get('description'), 2000)
    db.session.commit()
    log_activity('updated', 'finance', f'Updated finance entry #{id}')
    return jsonify({'success': True, 'item': row.to_dict()})


@app.route('/api/finance/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('finance')
def finance_delete(id):
    row = FinanceEntry.query.get_or_404(id)
    db.session.delete(row)
    db.session.commit()
    log_activity('deleted', 'finance', f'Deleted finance entry #{id}')
    return jsonify({'success': True})


# ==================== DEVELOPER TASKS ====================

@app.route('/api/devtools', methods=['GET'])
@permission_required('devtools')
def devtools_list():
    rows = DevTask.query.order_by(DevTask.id.desc()).all()
    return jsonify([r.to_dict() for r in rows])


@app.route('/api/devtools/add', methods=['POST'])
@permission_required('devtools')
def devtools_add():
    data = request.get_json(silent=True) or request.form
    title = sanitize_text(data.get('title'), 200)
    if not title:
        return jsonify({'error': 'Title required'}), 400
    try:
        progress = max(0, min(100, int(data.get('progress') or 0)))
    except Exception:
        progress = 0
    try:
        hours = float(data.get('hours') or 0)
    except Exception:
        hours = 0
    row = DevTask(
        user_name=session.get('user_name') or session.get('admin_username') or '',
        title=title,
        project=sanitize_text(data.get('project'), 200),
        description=sanitize_text(data.get('description'), 2000),
        status=sanitize_text(data.get('status'), 30) or 'todo',
        progress=progress,
        hours=hours,
        tech=sanitize_text(data.get('tech'), 200),
        deadline=sanitize_text(data.get('deadline'), 20),
    )
    db.session.add(row)
    db.session.commit()
    log_activity('created', 'devtools', f'Task: {title} ({row.status}, {progress}%)')
    return jsonify({'success': True, 'item': row.to_dict()})


@app.route('/api/devtools/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('devtools')
def devtools_update(id):
    row = DevTask.query.get_or_404(id)
    data = request.get_json(silent=True) or request.form
    if data.get('title'):
        row.title = sanitize_text(data.get('title'), 200)
    if data.get('project') is not None:
        row.project = sanitize_text(data.get('project'), 200)
    if data.get('description') is not None:
        row.description = sanitize_text(data.get('description'), 2000)
    if data.get('status'):
        row.status = sanitize_text(data.get('status'), 30)
    if data.get('progress') is not None:
        try:
            row.progress = max(0, min(100, int(data.get('progress') or 0)))
        except Exception:
            pass
    if data.get('hours') is not None:
        try:
            row.hours = float(data.get('hours') or 0)
        except Exception:
            pass
    if data.get('tech') is not None:
        row.tech = sanitize_text(data.get('tech'), 200)
    if data.get('deadline') is not None:
        row.deadline = sanitize_text(data.get('deadline'), 20)
    row.updated_at = datetime.utcnow()
    db.session.commit()
    log_activity('updated', 'devtools', f'Task: {row.title} → {row.status} {row.progress}%')
    return jsonify({'success': True, 'item': row.to_dict()})


@app.route('/api/devtools/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('devtools')
def devtools_delete(id):
    row = DevTask.query.get_or_404(id)
    title = row.title
    db.session.delete(row)
    db.session.commit()
    log_activity('deleted', 'devtools', f'Deleted task: {title}')
    return jsonify({'success': True})



# ==================== NOTIFICATIONS (for Argon / owner) ====================

@app.route('/api/notifications', methods=['GET'])
@login_required
def notifications_list():
    role = session.get('user_role', '')
    # Only owner sees notifications meant for owner
    if role != 'owner':
        return jsonify([])
    only_unread = request.args.get('unread') == '1'
    q = Notification.query.filter_by(for_role='owner')
    if only_unread:
        q = q.filter_by(is_read=False)
    rows = q.order_by(Notification.created_at.desc()).limit(50).all()
    unread = Notification.query.filter_by(for_role='owner', is_read=False).count()
    return jsonify({'items': [r.to_dict() for r in rows], 'unread': unread})


@app.route('/api/notifications/read/<int:id>', methods=['POST'])
@login_required
def notification_read(id):
    if session.get('user_role') != 'owner':
        return jsonify({'error': 'Forbidden'}), 403
    n = Notification.query.get_or_404(id)
    n.is_read = True
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/notifications/read-all', methods=['POST'])
@login_required
def notification_read_all():
    if session.get('user_role') != 'owner':
        return jsonify({'error': 'Forbidden'}), 403
    Notification.query.filter_by(for_role='owner', is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'success': True})



# ==================== BLOG ====================
@app.route('/api/blog', methods=['GET'])
def blog_public():
    posts = BlogPost.query.filter_by(status='published').order_by(BlogPost.id.desc()).all()
    return jsonify([p.to_dict() for p in posts])

@app.route('/api/blog/<int:id>', methods=['GET'])
def blog_one(id):
    p = BlogPost.query.get_or_404(id)
    if p.status != 'published' and not session.get('admin_logged_in'):
        return jsonify({'error': 'Not found'}), 404
    return jsonify(p.to_dict())

@app.route('/api/admin/blog', methods=['GET'])
@permission_required('blog')
def blog_admin_list():
    return jsonify([p.to_dict() for p in BlogPost.query.order_by(BlogPost.id.desc()).all()])

@app.route('/api/blog/add', methods=['POST'])
@permission_required('blog')
def blog_add():
    data = request.get_json(silent=True) or request.form
    title = sanitize_text(data.get('title'), 250)
    if not title:
        return jsonify({'error': 'Title required'}), 400
    slug = sanitize_text(data.get('slug'), 250) or title.lower().replace(' ', '-')[:200]
    p = BlogPost(
        title=title, slug=slug,
        content=sanitize_text(data.get('content'), 50000),
        excerpt=sanitize_text(data.get('excerpt'), 500),
        image=sanitize_text(data.get('image'), 500),
        author=session.get('user_name') or '',
        status=sanitize_text(data.get('status'), 20) or 'draft',
        seo_title=sanitize_text(data.get('seo_title'), 200),
        seo_description=sanitize_text(data.get('seo_description'), 300),
        created_at=now_npt().replace(tzinfo=None),
        updated_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(p)
    db.session.commit()
    log_activity('created', 'blog', f'Post: {title}')
    return jsonify({'success': True, 'item': p.to_dict()})

@app.route('/api/blog/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('blog')
def blog_update(id):
    p = BlogPost.query.get_or_404(id)
    data = request.get_json(silent=True) or request.form
    if data.get('title'): p.title = sanitize_text(data.get('title'), 250)
    if data.get('slug') is not None: p.slug = sanitize_text(data.get('slug'), 250)
    if data.get('content') is not None: p.content = sanitize_text(data.get('content'), 50000)
    if data.get('excerpt') is not None: p.excerpt = sanitize_text(data.get('excerpt'), 500)
    if data.get('image') is not None: p.image = sanitize_text(data.get('image'), 500)
    if data.get('status'): p.status = sanitize_text(data.get('status'), 20)
    if data.get('seo_title') is not None: p.seo_title = sanitize_text(data.get('seo_title'), 200)
    if data.get('seo_description') is not None: p.seo_description = sanitize_text(data.get('seo_description'), 300)
    p.updated_at = now_npt().replace(tzinfo=None)
    db.session.commit()
    log_activity('updated', 'blog', f'Post: {p.title}')
    return jsonify({'success': True, 'item': p.to_dict()})

@app.route('/api/blog/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('blog')
def blog_delete(id):
    p = BlogPost.query.get_or_404(id)
    t = p.title
    db.session.delete(p)
    db.session.commit()
    log_activity('deleted', 'blog', f'Post: {t}')
    return jsonify({'success': True})

# ==================== FAQ ====================
@app.route('/api/faq', methods=['GET'])
def faq_list():
    return jsonify([f.to_dict() for f in FAQ.query.order_by(FAQ.sort_order, FAQ.id).all()])

@app.route('/api/faq/add', methods=['POST'])
@permission_required('faq')
def faq_add():
    data = request.get_json(silent=True) or {}
    q = sanitize_text(data.get('question'), 300)
    if not q: return jsonify({'error': 'Question required'}), 400
    f = FAQ(question=q, answer=sanitize_text(data.get('answer'), 5000), sort_order=int(data.get('sort_order') or 0))
    db.session.add(f); db.session.commit()
    log_activity('created', 'faq', q[:80])
    return jsonify({'success': True, 'item': f.to_dict()})

@app.route('/api/faq/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('faq')
def faq_update(id):
    f = FAQ.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    if data.get('question'): f.question = sanitize_text(data.get('question'), 300)
    if data.get('answer') is not None: f.answer = sanitize_text(data.get('answer'), 5000)
    if data.get('sort_order') is not None: f.sort_order = int(data.get('sort_order') or 0)
    db.session.commit()
    log_activity('updated', 'faq', f.question[:80])
    return jsonify({'success': True, 'item': f.to_dict()})

@app.route('/api/faq/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('faq')
def faq_delete(id):
    f = FAQ.query.get_or_404(id)
    db.session.delete(f); db.session.commit()
    log_activity('deleted', 'faq', 'FAQ deleted')
    return jsonify({'success': True})

# ==================== PRICING ====================
@app.route('/api/pricing', methods=['GET'])
def pricing_list():
    return jsonify([p.to_dict() for p in PricingPackage.query.order_by(PricingPackage.sort_order, PricingPackage.id).all()])

@app.route('/api/pricing/add', methods=['POST'])
@permission_required('pricing')
def pricing_add():
    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get('name'), 100)
    if not name: return jsonify({'error': 'Name required'}), 400
    feats = data.get('features_raw') or data.get('features') or ''
    if isinstance(feats, list): feats = '\n'.join(feats)
    p = PricingPackage(
        name=name, price=sanitize_text(data.get('price'), 50),
        description=sanitize_text(data.get('description'), 1000),
        features=sanitize_text(feats, 3000),
        highlighted=bool(data.get('highlighted')),
        sort_order=int(data.get('sort_order') or 0)
    )
    db.session.add(p); db.session.commit()
    log_activity('created', 'pricing', name)
    return jsonify({'success': True, 'item': p.to_dict()})

@app.route('/api/pricing/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('pricing')
def pricing_update(id):
    p = PricingPackage.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    if data.get('name'): p.name = sanitize_text(data.get('name'), 100)
    if data.get('price') is not None: p.price = sanitize_text(data.get('price'), 50)
    if data.get('description') is not None: p.description = sanitize_text(data.get('description'), 1000)
    feats = data.get('features_raw') if data.get('features_raw') is not None else data.get('features')
    if feats is not None:
        if isinstance(feats, list): feats = '\n'.join(feats)
        p.features = sanitize_text(feats, 3000)
    if 'highlighted' in data: p.highlighted = bool(data.get('highlighted'))
    if data.get('sort_order') is not None: p.sort_order = int(data.get('sort_order') or 0)
    db.session.commit()
    log_activity('updated', 'pricing', p.name)
    return jsonify({'success': True, 'item': p.to_dict()})

@app.route('/api/pricing/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('pricing')
def pricing_delete(id):
    p = PricingPackage.query.get_or_404(id)
    db.session.delete(p); db.session.commit()
    log_activity('deleted', 'pricing', 'Package deleted')
    return jsonify({'success': True})

# ==================== LEADS ====================
@app.route('/api/leads', methods=['GET'])
@permission_required('leads')
def leads_list():
    return jsonify([l.to_dict() for l in Lead.query.order_by(Lead.id.desc()).all()])

@app.route('/api/leads/add', methods=['POST'])
@permission_required('leads')
def leads_add():
    data = request.get_json(silent=True) or {}
    deal_amount = 0
    try:
        deal_amount = float(data.get('deal_amount') or 0)
    except Exception:
        deal_amount = 0
    l = Lead(
        name=sanitize_text(data.get('name'), 100),
        email=sanitize_text(data.get('email'), 150),
        phone=sanitize_text(data.get('phone'), 50),
        source=sanitize_text(data.get('source'), 100),
        status=sanitize_text(data.get('status'), 30) or 'new',
        notes=sanitize_text(data.get('notes'), 2000),
        assigned_to=sanitize_text(data.get('assigned_to'), 100),
        deal_amount=deal_amount,
        project_deadline=sanitize_text(data.get('project_deadline'), 50),
        project_timeline=sanitize_text(data.get('project_timeline'), 100),
        created_at=now_npt().replace(tzinfo=None),
        updated_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(l); db.session.commit()
    log_activity('created', 'lead', f'{l.name} ({l.status})')
    try:
        u = current_user()
        by = (u.full_name or u.username) if u else 'admin'
        notify_lead_change(l, 'created', by)
        if (l.status or '').lower() == 'won' and (l.deal_amount or 0) > 0:
            sync_lead_won_to_finance(l, by)
    except Exception as e:
        print('[lead notify]', e)
    return jsonify({'success': True, 'item': l.to_dict()})

@app.route('/api/leads/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('leads')
def leads_update(id):
    l = Lead.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    for field in ('name', 'email', 'phone', 'source', 'status', 'notes', 'assigned_to', 'project_deadline', 'project_timeline'):
        if data.get(field) is not None:
            setattr(l, field, sanitize_text(data.get(field), 2000 if field == 'notes' else 150))
    if data.get('deal_amount') is not None:
        try:
            l.deal_amount = float(data.get('deal_amount') or 0)
        except Exception:
            pass
    l.updated_at = now_npt().replace(tzinfo=None)
    db.session.commit()
    log_activity('updated', 'lead', f'{l.name} → {l.status}')
    try:
        u = current_user()
        by = (u.full_name or u.username) if u else 'admin'
        notify_lead_change(l, 'updated', by)
        if (l.status or '').lower() == 'won' and (l.deal_amount or 0) > 0:
            sync_lead_won_to_finance(l, by)
    except Exception as e:
        print('[lead notify]', e)
    return jsonify({'success': True, 'item': l.to_dict()})

@app.route('/api/leads/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('leads')
def leads_delete(id):
    l = Lead.query.get_or_404(id)
    db.session.delete(l); db.session.commit()
    log_activity('deleted', 'lead', 'Lead deleted')
    return jsonify({'success': True})

# ==================== TICKETS ====================
@app.route('/api/tickets', methods=['GET'])
@permission_required('tickets')
def tickets_list():
    return jsonify([t.to_dict() for t in Ticket.query.order_by(Ticket.id.desc()).all()])

@app.route('/api/tickets/add', methods=['POST'])
def tickets_add():
    # Public can create; admin also
    data = request.get_json(silent=True) or {}
    subject = sanitize_text(data.get('subject'), 200)
    if not subject:
        return jsonify({'error': 'Subject required'}), 400
    t = Ticket(
        subject=subject,
        description=sanitize_text(data.get('description'), 3000),
        status='open',
        priority=sanitize_text(data.get('priority'), 20) or 'medium',
        client_name=sanitize_text(data.get('client_name') or data.get('name'), 100),
        client_email=sanitize_text(data.get('client_email') or data.get('email'), 150),
        assigned_to=sanitize_text(data.get('assigned_to'), 100),
        created_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(t); db.session.commit()
    try:
        create_owner_notification(t.client_name or 'Client', 'created', 'ticket', f'{subject}')
    except Exception:
        pass
    try:
        u = current_user()
        by = (u.full_name or u.username) if u else 'public/client'
        notify_ticket_change(t, 'created', by)
    except Exception as e:
        print('[ticket notify]', e)
    return jsonify({'success': True, 'item': t.to_dict()})

@app.route('/api/tickets/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('tickets')
def tickets_update(id):
    t = Ticket.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    for field in ('subject', 'description', 'status', 'priority', 'assigned_to', 'client_name', 'client_email'):
        if data.get(field) is not None:
            setattr(t, field, sanitize_text(data.get(field), 3000 if field == 'description' else 200))
    db.session.commit()
    log_activity('updated', 'ticket', f'{t.subject} → {t.status}')
    try:
        u = current_user()
        by = (u.full_name or u.username) if u else 'admin'
        notify_ticket_change(t, 'updated', by)
    except Exception as e:
        print('[ticket notify]', e)
    return jsonify({'success': True, 'item': t.to_dict()})

@app.route('/api/tickets/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('tickets')
def tickets_delete(id):
    t = Ticket.query.get_or_404(id)
    db.session.delete(t); db.session.commit()
    log_activity('deleted', 'ticket', 'Ticket deleted')
    return jsonify({'success': True})

# ==================== NEWSLETTER & QUOTE ====================
@app.route('/api/newsletter', methods=['POST'])
def newsletter_sub():
    data = request.get_json(silent=True) or {}
    email = sanitize_text(data.get('email'), 150)
    if not email or '@' not in email:
        return jsonify({'error': 'Valid email required'}), 400
    if Newsletter.query.filter_by(email=email).first():
        return jsonify({'success': True, 'message': 'Already subscribed'})
    db.session.add(Newsletter(email=email, created_at=now_npt().replace(tzinfo=None)))
    db.session.commit()
    return jsonify({'success': True, 'message': 'Subscribed successfully!'})

@app.route('/api/admin/newsletter', methods=['GET'])
@permission_required('messages')
def newsletter_list():
    return jsonify([n.to_dict() for n in Newsletter.query.order_by(Newsletter.id.desc()).all()])

@app.route('/api/quote', methods=['POST'])
def quote_submit():
    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get('name'), 100)
    email = sanitize_text(data.get('email'), 150)
    if not name or not email:
        return jsonify({'error': 'Name and email required'}), 400
    q = QuoteRequest(
        name=name, email=email,
        phone=sanitize_text(data.get('phone'), 50),
        package=sanitize_text(data.get('package'), 100),
        budget=sanitize_text(data.get('budget'), 50),
        message=sanitize_text(data.get('message'), 3000),
        created_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(q); db.session.commit()
    try:
        create_owner_notification(name, 'created', 'quote', f'Quote request — {q.package or "custom"}')
        send_contact_email(name, email, q.phone, f'QUOTE REQUEST\nPackage: {q.package}\nBudget: {q.budget}\n\n{q.message}')
    except Exception:
        pass
    client_msg = ''
    try:
        _, plain = ensure_client_user(name, email, q.phone)
        if plain:
            client_msg = ' Portal account created — check your email for login details.'
    except Exception as e:
        print('[auto client quote]', e)
    try:
        create_owner_notification(name, 'created', 'quote', 'Quote request — ' + (q.package or 'custom'))
        send_contact_email(name, email, q.phone, 'QUOTE REQUEST\nPackage: ' + str(q.package) + '\nBudget: ' + str(q.budget) + '\n\n' + str(q.message))
    except Exception:
        pass
    return jsonify({'success': True, 'message': 'Quote request sent!' + client_msg})

@app.route('/api/admin/quotes', methods=['GET'])
@permission_required('messages')
def quotes_list():
    return jsonify([q.to_dict() for q in QuoteRequest.query.order_by(QuoteRequest.id.desc()).all()])

# ==================== MEDIA / BACKUP / PASSWORD ====================
@app.route('/api/media', methods=['GET'])
@permission_required('media')
def media_list():
    folder = app.config['UPLOAD_FOLDER']
    files = []
    if os.path.isdir(folder):
        for fn in sorted(os.listdir(folder), reverse=True):
            path = os.path.join(folder, fn)
            if os.path.isfile(path):
                files.append({
                    'name': fn,
                    'url': f'/static/uploads/{fn}',
                    'size': os.path.getsize(path)
                })
    return jsonify(files)

@app.route('/api/media/upload', methods=['POST'])
@permission_required('media')
def media_upload():
    if 'file' not in request.files and 'image_file' not in request.files:
        return jsonify({'error': 'No file'}), 400
    f = request.files.get('file') or request.files.get('image_file')
    saved = save_uploaded_file(f)
    if not saved:
        return jsonify({'error': 'Invalid file'}), 400
    log_activity('created', 'media', saved)
    return jsonify({'success': True, 'url': saved})

@app.route('/api/backup', methods=['GET'])
@permission_required('backup')
def backup_export():
    data = {
        'exported_at': npt_str(),
        'timezone': 'Asia/Kathmandu',
        'team': [t.to_dict() for t in Team.query.all()],
        'projects': [p.to_dict() for p in Project.query.all()],
        'services': [s.to_dict() for s in Service.query.all()],
        'testimonials': [t.to_dict() for t in Testimonial.query.all()],
        'settings': (Settings.query.first().to_dict() if Settings.query.first() else {}),
        'blog': [b.to_dict() for b in BlogPost.query.all()],
        'faq': [f.to_dict() for f in FAQ.query.all()],
        'pricing': [p.to_dict() for p in PricingPackage.query.all()],
        'leads': [l.to_dict() for l in Lead.query.all()],
        'finance': [f.to_dict() for f in FinanceEntry.query.all()],
        'marketing': [m.to_dict() for m in MarketingLog.query.all()],
        'devtools': [d.to_dict() for d in DevTask.query.all()],
    }
    return jsonify(data)

@app.route('/api/change-password', methods=['POST'])
@login_required
def change_password():
    data = request.get_json(silent=True) or {}
    current = data.get('current_password') or ''
    new = data.get('new_password') or ''
    if len(new) < 6:
        return jsonify({'error': 'New password min 6 chars'}), 400
    user = current_user()
    if not user or not user.check_password(current):
        return jsonify({'error': 'Current password incorrect'}), 400
    user.set_password(new)
    db.session.commit()
    log_activity('updated', 'system', 'Password changed')
    return jsonify({'success': True, 'message': 'Password updated'})

@app.route('/api/task-comments/<int:task_id>', methods=['GET'])
@permission_required('devtools')
def task_comments(task_id):
    rows = TaskComment.query.filter_by(task_id=task_id).order_by(TaskComment.id).all()
    return jsonify([r.to_dict() for r in rows])

@app.route('/api/task-comments/add', methods=['POST'])
@permission_required('devtools')
def task_comment_add():
    data = request.get_json(silent=True) or {}
    task_id = int(data.get('task_id') or 0)
    comment = sanitize_text(data.get('comment'), 2000)
    if not task_id or not comment:
        return jsonify({'error': 'task_id and comment required'}), 400
    c = TaskComment(
        task_id=task_id,
        user_name=session.get('user_name') or '',
        comment=comment,
        created_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(c); db.session.commit()
    return jsonify({'success': True, 'item': c.to_dict()})

@app.route('/api/server-time', methods=['GET'])
def server_time():
    return jsonify({'timezone': 'Asia/Kathmandu', 'now': npt_str(), 'date': npt_date()})


# ==================== QUOTES / INVOICES / PAYMENTS / CLIENTS / CHARTS ====================

@app.route('/api/quotes', methods=['GET'])
@login_required
def quotes_list_v2():
    role = session.get('user_role')
    perms = PERMISSIONS.get(role, set())
    if role != 'owner' and 'quotes' not in perms and 'messages' not in perms:
        return jsonify({'error': 'Forbidden'}), 403
    return jsonify([q.to_dict() for q in QuoteRequest.query.order_by(QuoteRequest.id.desc()).all()])

@app.route('/api/quotes/delete/<int:id>', methods=['POST', 'DELETE'])
@login_required
def quotes_delete_v2(id):
    role = session.get('user_role')
    perms = PERMISSIONS.get(role, set())
    if role != 'owner' and 'quotes' not in perms and 'messages' not in perms:
        return jsonify({'error': 'Forbidden'}), 403
    q = QuoteRequest.query.get_or_404(id)
    db.session.delete(q)
    db.session.commit()
    log_activity('deleted', 'quote', 'Quote deleted')
    return jsonify({'success': True})

@app.route('/api/invoices', methods=['GET'])
@permission_required('invoices')
def invoices_list():
    return jsonify([i.to_dict() for i in Invoice.query.order_by(Invoice.id.desc()).all()])

@app.route('/api/invoices/add', methods=['POST'])
@permission_required('invoices')
def invoices_add():
    data = request.get_json(silent=True) or {}
    items = data.get('items') or []
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            items = []
    subtotal = sum(float(x.get('amount') or 0) for x in items)
    tax = float(data.get('tax') or 0)
    total = subtotal + tax
    count = Invoice.query.count() + 1
    inv_no = sanitize_text(data.get('invoice_no'), 50) or ('BAM-' + now_npt().strftime('%Y%m') + '-' + str(count).zfill(4))
    inv = Invoice(
        invoice_no=inv_no,
        client_name=sanitize_text(data.get('client_name'), 150),
        client_email=sanitize_text(data.get('client_email'), 150),
        client_phone=sanitize_text(data.get('client_phone'), 50),
        project=sanitize_text(data.get('project'), 200),
        items=json.dumps(items),
        subtotal=subtotal, tax=tax, total=total,
        status=sanitize_text(data.get('status'), 30) or 'draft',
        due_date=sanitize_text(data.get('due_date'), 20),
        notes=sanitize_text(data.get('notes'), 2000),
        created_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(inv)
    db.session.commit()
    log_activity('created', 'invoice', inv_no + ' Rs ' + str(total))
    return jsonify({'success': True, 'item': inv.to_dict()})

@app.route('/api/invoices/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('invoices')
def invoices_update(id):
    inv = Invoice.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    for f in ('client_name', 'client_email', 'client_phone', 'project', 'status', 'due_date', 'notes', 'invoice_no'):
        if data.get(f) is not None:
            setattr(inv, f, sanitize_text(data.get(f), 2000 if f == 'notes' else 150))
    if data.get('items') is not None:
        items = data.get('items')
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except Exception:
                items = []
        inv.items = json.dumps(items)
        inv.subtotal = sum(float(x.get('amount') or 0) for x in items)
    if data.get('tax') is not None:
        inv.tax = float(data.get('tax') or 0)
    inv.total = (inv.subtotal or 0) + (inv.tax or 0)
    db.session.commit()
    log_activity('updated', 'invoice', (inv.invoice_no or '') + ' -> ' + (inv.status or ''))
    return jsonify({'success': True, 'item': inv.to_dict()})

@app.route('/api/invoices/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('invoices')
def invoices_delete(id):
    inv = Invoice.query.get_or_404(id)
    db.session.delete(inv)
    db.session.commit()
    log_activity('deleted', 'invoice', 'Invoice deleted')
    return jsonify({'success': True})

@app.route('/invoice/<int:id>')
def invoice_print_page(id):
    inv = Invoice.query.get_or_404(id)
    d = inv.to_dict()
    rows = []
    for i in d.get('items') or []:
        amt = float(i.get('amount') or 0)
        rows.append('<tr><td>' + str(i.get('desc') or '') + '</td><td style="text-align:right">Rs ' + '{:,.2f}'.format(amt) + '</td></tr>')
    row_html = ''.join(rows)
    html = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"><title>' + str(d.get('invoice_no')) + '</title>'
        '<style>body{font-family:system-ui;max-width:800px;margin:40px auto;color:#111}'
        'table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #ddd}'
        '.muted{color:#666}.total{font-size:1.3rem;font-weight:700}'
        '@media print{.no-print{display:none}}</style></head><body>'
        '<button class="no-print" onclick="window.print()">Print / Save PDF</button>'
        '<h1>BAM Studio</h1>'
        '<p class="muted">Invoice <strong>' + str(d.get('invoice_no')) + '</strong> · ' + str(d.get('created_at')) + ' (NPT)</p>'
        '<p><strong>Bill to:</strong> ' + str(d.get('client_name')) + '<br>' + str(d.get('client_email')) + ' · ' + str(d.get('client_phone'))
        + '<br>Project: ' + str(d.get('project')) + '</p>'
        '<table><thead><tr><th>Description</th><th style="text-align:right">Amount</th></tr></thead><tbody>'
        + row_html + '</tbody></table>'
        '<p style="text-align:right">Subtotal: Rs ' + '{:,.2f}'.format(float(d.get('subtotal') or 0))
        + '<br>Tax: Rs ' + '{:,.2f}'.format(float(d.get('tax') or 0))
        + '<br><span class="total">Total: Rs ' + '{:,.2f}'.format(float(d.get('total') or 0)) + '</span></p>'
        '<p>Status: <strong>' + str(d.get('status')) + '</strong> · Due: ' + str(d.get('due_date') or '-') + '</p>'
        '<p class="muted">' + str(d.get('notes') or '') + '</p>'
        '<p class="muted">Pay via eSewa / Khalti / Bank — contact BAM Studio</p>'
        '</body></html>'
    )
    return html

@app.route('/api/payments', methods=['GET'])
@permission_required('payments')
def payments_list():
    return jsonify([p.to_dict() for p in PaymentLog.query.order_by(PaymentLog.id.desc()).all()])

@app.route('/api/payments/add', methods=['POST'])
@permission_required('payments')
def payments_add():
    data = request.get_json(silent=True) or {}
    p = PaymentLog(
        method=sanitize_text(data.get('method'), 30) or 'esewa',
        amount=float(data.get('amount') or 0),
        reference=sanitize_text(data.get('reference'), 150),
        client_name=sanitize_text(data.get('client_name'), 150),
        invoice_no=sanitize_text(data.get('invoice_no'), 50),
        status=sanitize_text(data.get('status'), 30) or 'pending',
        notes=sanitize_text(data.get('notes'), 1000),
        created_at=now_npt().replace(tzinfo=None),
    )
    db.session.add(p)
    db.session.commit()
    log_activity('created', 'payment', str(p.method) + ' Rs ' + str(p.amount))
    return jsonify({'success': True, 'item': p.to_dict()})

@app.route('/api/payments/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('payments')
def payments_update(id):
    p = PaymentLog.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    if data.get('status'):
        p.status = sanitize_text(data.get('status'), 30)
    if data.get('reference') is not None:
        p.reference = sanitize_text(data.get('reference'), 150)
    if data.get('notes') is not None:
        p.notes = sanitize_text(data.get('notes'), 1000)
    if data.get('amount') is not None:
        p.amount = float(data.get('amount') or 0)
    db.session.commit()
    return jsonify({'success': True, 'item': p.to_dict()})

@app.route('/api/payments/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('payments')
def payments_delete(id):
    p = PaymentLog.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/clients', methods=['GET'])
@login_required
def clients_list():
    # Allow tickets/leads users to read names for dropdowns; full clients perm for write elsewhere
    u = current_user()
    role = (u.role if u else '') or session.get('user_role', '')
    perms = PERMISSIONS.get(role, set())
    if role != 'owner' and 'clients' not in perms and 'tickets' not in perms and 'leads' not in perms:
        return jsonify({'error': 'Forbidden'}), 403
    return jsonify([c.to_dict() for c in ClientUser.query.order_by(ClientUser.id.desc()).all()])

@app.route('/api/clients/add', methods=['POST'])
@permission_required('clients')
def clients_add():
    data = request.get_json(silent=True) or {}
    email = sanitize_text(data.get('email'), 150).lower()
    password = data.get('password') or 'client123'
    if not email:
        return jsonify({'error': 'Email required'}), 400
    pids = data.get('project_ids') or []
    if isinstance(pids, str):
        try:
            pids = json.loads(pids)
        except Exception:
            pids = []
    # normalize ids to int
    pids = [int(x) for x in pids if str(x).isdigit() or isinstance(x, int)]
    existing = ClientUser.query.filter_by(email=email).first()
    if existing:
        # update existing instead of error
        if data.get('name'):
            existing.name = sanitize_text(data.get('name'), 100)
        if data.get('company') is not None:
            existing.company = sanitize_text(data.get('company'), 150)
        existing.project_ids = json.dumps(pids)
        if password and password != 'client123':
            existing.set_password(password)
        existing.active = True
        db.session.commit()
        log_activity('updated', 'client', email + ' (upsert)')
        return jsonify({'success': True, 'item': existing.to_dict(), 'updated': True})
    c = ClientUser(
        name=sanitize_text(data.get('name'), 100),
        email=email,
        company=sanitize_text(data.get('company'), 150),
        project_ids=json.dumps(pids),
        active=True,
    )
    c.set_password(password)
    try:
        db.session.add(c)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Could not create client: ' + str(e)}), 400
    log_activity('created', 'client', email)
    return jsonify({'success': True, 'item': c.to_dict()})

@app.route('/api/clients/update/<int:id>', methods=['POST', 'PUT'])
@permission_required('clients')
def clients_update(id):
    c = ClientUser.query.get_or_404(id)
    data = request.get_json(silent=True) or {}
    if data.get('name') is not None:
        c.name = sanitize_text(data.get('name'), 100)
    if data.get('company') is not None:
        c.company = sanitize_text(data.get('company'), 150)
    if data.get('project_ids') is not None:
        pids = data.get('project_ids')
        if isinstance(pids, str):
            try:
                pids = json.loads(pids)
            except Exception:
                pids = []
        clean = []
        for x in (pids or []):
            try:
                clean.append(int(x))
            except Exception:
                pass
        c.project_ids = json.dumps(clean)
    if data.get('password'):
        c.set_password(data.get('password'))
    if 'active' in data:
        c.active = bool(data.get('active'))
    if data.get('name') is not None:
        c.name = sanitize_text(data.get('name'), 100)
    if data.get('email'):
        c.email = sanitize_text(data.get('email'), 150).lower()
    db.session.commit()
    return jsonify({'success': True, 'item': c.to_dict()})

@app.route('/api/clients/delete/<int:id>', methods=['POST', 'DELETE'])
@permission_required('clients')
def clients_delete(id):
    c = ClientUser.query.get_or_404(id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/client/login', methods=['POST'])
def client_login():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip()
    password = data.get('password') or ''
    c = ClientUser.query.filter_by(email=email, active=True).first()
    if c and c.check_password(password):
        session['client_logged_in'] = True
        session['client_id'] = c.id
        return jsonify({'success': True, 'client': c.to_dict()})
    return jsonify({'error': 'Invalid login'}), 401

@app.route('/client/logout', methods=['POST'])
def client_logout():
    session.pop('client_logged_in', None)
    session.pop('client_id', None)
    return jsonify({'success': True})

@app.route('/client/me', methods=['GET'])
def client_me():
    if not session.get('client_logged_in'):
        return jsonify({'logged_in': False})
    c = db.session.get(ClientUser, session.get('client_id'))
    if not c:
        return jsonify({'logged_in': False})
    try:
        pids = json.loads(c.project_ids) if c.project_ids else []
    except Exception:
        pids = []
    pids = [int(x) for x in pids if str(x).isdigit() or isinstance(x, int)]
    projects = []
    for pid in pids:
        pr = db.session.get(Project, pid)
        if pr:
            projects.append(pr.to_dict())
    email = (c.email or '').lower()
    name = (c.name or '').strip()
    inv_q = Invoice.query
    invoices = []
    for inv in inv_q.order_by(Invoice.id.desc()).limit(50).all():
        em = (inv.client_email or '').lower()
        nm = (inv.client_name or '').strip()
        if (email and em == email) or (name and nm and nm.lower() == name.lower()):
            invoices.append(inv.to_dict())
    return jsonify({
        'logged_in': True,
        'client': c.to_dict(),
        'projects': projects,
        'invoices': invoices[:20],
        'debug_project_ids': pids
    })

@app.route('/portal')
@app.route('/client')
def client_portal_page():
    return _read_html('index.html')

@app.route('/api/admin/charts', methods=['GET'])
@login_required
def admin_charts():
    entries = FinanceEntry.query.all()
    by_month = {}
    for e in entries:
        key = (e.date or '')[:7] or 'unknown'
        if key not in by_month:
            by_month[key] = {'income': 0, 'expense': 0}
        if e.entry_type == 'income':
            by_month[key]['income'] += e.amount or 0
        else:
            by_month[key]['expense'] += e.amount or 0
    leads = Lead.query.all()
    lead_status = {}
    for l in leads:
        st = l.status or 'new'
        lead_status[st] = lead_status.get(st, 0) + 1
    return jsonify({
        'finance_by_month': by_month,
        'leads_by_status': lead_status,
        'totals': {
            'leads': len(leads),
            'quotes': QuoteRequest.query.count(),
            'invoices': Invoice.query.count() if True else 0,
            'tickets_open': Ticket.query.filter(Ticket.status != 'closed').count(),
        }
    })


@app.route('/client/forgot', methods=['POST'])
def client_forgot():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    c = ClientUser.query.filter_by(email=email, active=True).first()
    # Always generic message (no email enumeration)
    if not c:
        return jsonify({'success': True, 'message': 'If registered, OTP was sent to your email.'})
    import random
    from datetime import timedelta
    code = str(random.randint(100000, 999999))
    exp = now_npt().replace(tzinfo=None) + timedelta(minutes=10)
    OTPCode.query.filter_by(email=email, purpose='reset', used=False).update({'used': True})
    db.session.add(OTPCode(email=email, code=code, purpose='reset', expires_at=exp, used=False))
    db.session.commit()
    send_otp_email(email, code)
    return jsonify({'success': True, 'message': 'If registered, OTP was sent to your email.'})

@app.route('/client/reset-password', methods=['POST'])
def client_reset_password():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    code = (data.get('otp') or data.get('code') or '').strip()
    new_pass = data.get('new_password') or data.get('password') or ''
    if len(new_pass) < 6:
        return jsonify({'error': 'Password min 6 characters'}), 400
    row = OTPCode.query.filter_by(email=email, code=code, purpose='reset', used=False).order_by(OTPCode.id.desc()).first()
    if not row:
        return jsonify({'error': 'Invalid OTP'}), 400
    if row.expires_at < now_npt().replace(tzinfo=None):
        return jsonify({'error': 'OTP expired'}), 400
    c = ClientUser.query.filter_by(email=email, active=True).first()
    if not c:
        return jsonify({'error': 'Account not found'}), 404
    c.set_password(new_pass)
    row.used = True
    db.session.commit()
    return jsonify({'success': True, 'message': 'Password updated. You can login now.'})


@app.route('/api/client/magic-login', methods=['POST', 'GET'])
def client_magic_login():
    token = request.args.get('token') or (request.get_json(silent=True) or {}).get('token') or ''
    token = (token or '').strip()
    if not token:
        return jsonify({'error': 'Missing token'}), 400
    c = ClientUser.query.filter_by(magic_token=token, active=True).first()
    if not c:
        return jsonify({'error': 'Invalid or expired link'}), 400
    if c.magic_expires and c.magic_expires < now_npt().replace(tzinfo=None):
        return jsonify({'error': 'Link expired. Use forgot password or contact us.'}), 400
    session['client_logged_in'] = True
    session['client_id'] = c.id
    # one-time optional: keep token for 7 days multi-use or clear - keep for 7 days
    return jsonify({'success': True, 'client': c.to_dict()})


# Seed on import for gunicorn / Render
with app.app_context():
    try:
        seed_database()
    except Exception as e:
        print('[seed]', e)


@app.route('/api/settings/clear-bg', methods=['POST'])
@login_required
def settings_clear_bg():
    role = session.get('user_role')
    if role != 'owner' and session.get('admin_username') not in ('admin', 'argon'):
        return jsonify({'error': 'Only admin/owner'}), 403
    data = request.get_json(silent=True) or {}
    which = (data.get('which') or '').strip()  # hero | site | both
    s = Settings.query.first()
    if not s:
        return jsonify({'error': 'No settings'}), 404
    if which in ('hero', 'both'):
        s.hero_bg = ''
    if which in ('site', 'both'):
        s.site_bg = ''
    db.session.commit()
    log_activity('updated', 'settings', 'Cleared background: ' + which)
    return jsonify({'success': True, 'settings': s.to_dict()})

@app.route('/api/admin/test-mail', methods=['POST'])
@login_required
def admin_test_mail():
    if session.get('user_role') != 'owner' and session.get('admin_username') not in ('admin', 'argon'):
        return jsonify({'error': 'Owner only'}), 403
    ok = send_contact_email('Test User', 'test@example.com', '9800000000', 'This is a test contact email from BAM Studio admin.')
    return jsonify({'success': ok, 'message': 'Test mail sent' if ok else 'Mail failed — check MAIL_USERNAME / MAIL_PASSWORD (Gmail App Password)'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
