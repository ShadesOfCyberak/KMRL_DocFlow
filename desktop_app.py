import sys
import json
import requests
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit, QListWidget, QListWidgetItem,
    QStackedWidget, QFrame, QScrollArea, QComboBox, QFileDialog,
    QMessageBox, QTabWidget, QSplitter, QCheckBox, QDialog, QDialogButtonBox,
    QCalendarWidget, QDateEdit, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve, QUrl, QDate
from PyQt6.QtGui import QFont, QPalette, QColor, QIcon, QLinearGradient, QPainter, QPixmap
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWebEngineWidgets import QWebEngineView

# Configuration
API_BASE_URL = "http://localhost:8000"

class GradientWidget(QWidget):
    """Widget with gradient background"""
    def __init__(self, parent=None):
        super().__init__(parent)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#FF512F"))
        gradient.setColorAt(1, QColor("#DD2476"))
        painter.fillRect(self.rect(), gradient)

class ModernButton(QPushButton):
    """Modern button with hover effects"""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
    def enterEvent(self, event):
        self.setStyleSheet(self.styleSheet().replace("transform: scale(1);", "transform: scale(1.05);"))
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        self.setStyleSheet(self.styleSheet().replace("transform: scale(1.05);", "transform: scale(1);"))
        super().leaveEvent(event)

class APIWorker(QThread):
    """Background thread for API calls"""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    
    def __init__(self, endpoint, method="GET", data=None, files=None, token=None):
        super().__init__()
        self.endpoint = endpoint
        self.method = method
        self.data = data
        self.files = files
        self.token = token
    
    def run(self):
        try:
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            
            url = f"{API_BASE_URL}{self.endpoint}"
            
            if self.method == "GET":
                response = requests.get(url, headers=headers)
            elif self.method == "POST":
                if self.files:
                    response = requests.post(url, headers=headers, data=self.data, files=self.files)
                else:
                    response = requests.post(url, headers=headers, data=self.data)
            elif self.method == "DELETE":
                response = requests.delete(url, headers=headers)
            
            if response.status_code in [200, 201]:
                self.finished.emit(response.json())
            else:
                self.error.emit(response.json().get('detail', 'Unknown error'))
        except Exception as e:
            self.error.emit(f"Connection error: {str(e)}")

    def __del__(self):
        self.quit()
        self.wait()

class UploadWorker(QThread):
    """Background thread specifically for file uploads"""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    
    def __init__(self, upload_data, token):
        super().__init__()
        self.upload_data = upload_data
        self.token = token
    
    def run(self):
        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            url = f"{API_BASE_URL}/documents/upload"
            
            # Prepare form data
            data = {
                "title": self.upload_data["title"],
                "description": self.upload_data["description"],
                "receiving_departments": self.upload_data["receiving_departments"]
            }
            
            # Prepare file data
            files = {
                "file": (self.upload_data["filename"], self.upload_data["file_content"])
            }
            
            response = requests.post(url, headers=headers, data=data, files=files)
            
            if response.status_code in [200, 201]:
                self.finished.emit(response.json())
            else:
                self.error.emit(response.json().get('detail', 'Unknown error'))
        except Exception as e:
            self.error.emit(f"Connection error: {str(e)}")

    def __del__(self):
        self.quit()
        self.wait()

class LoginWidget(GradientWidget):
    """Enhanced login screen with modern design"""
    login_success = pyqtSignal(dict, str)
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Left side - Branding
        left_widget = QWidget()
        left_widget.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                                       stop:0 #667eea, stop:1 #764ba2);
            border-radius: 0px;
        """)
        left_layout = QVBoxLayout()
        left_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        branding_container = QWidget()
        branding_container.setMaximumWidth(650)
        branding_layout = QVBoxLayout()
        
        # App Icon
        icon_label = QLabel("🚇")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("""
            font-size: 80px;
            margin-bottom: 20px;
        """)
        branding_layout.addWidget(icon_label)
        
        # App Name
        app_name = QLabel("        KMRL DocFlow       ")
        app_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_name.setFont(QFont("Segoe UI", 32, QFont.Weight.Bold))
        app_name.setStyleSheet("color: white; margin-bottom: 10px;")
        branding_layout.addWidget(app_name)
        
        # Tagline
        tagline = QLabel("Smart Document Management System")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setFont(QFont("Segoe UI", 16))
        tagline.setStyleSheet("color: rgba(255,255,255,0.8); margin-bottom: 40px;")
        branding_layout.addWidget(tagline)
        
        # Features
        features = [
            "🔐 Secure Authentication",
            "📄 AI-Powered Summaries",
            "🚀 Fast & Reliable",
            "📱 Modern Interface"
        ]
        
        for feature in features:
            feature_label = QLabel(feature)
            feature_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            feature_label.setFont(QFont("Segoe UI", 12))
            feature_label.setStyleSheet("color: white; margin: 5px 0;")
            branding_layout.addWidget(feature_label)
        
        branding_container.setLayout(branding_layout)
        left_layout.addWidget(branding_container)
        left_widget.setLayout(left_layout)
        
        # Right side - Login Form
        right_widget = QWidget()
        right_widget.setStyleSheet("background: white;")
        right_layout = QVBoxLayout()
        right_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        form_container = QWidget()
        form_container.setMaximumWidth(400)
        form_layout = QVBoxLayout()
        
        # Form Header
        form_header = QLabel("Welcome Back!")
        form_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_header.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        form_header.setStyleSheet("color: #333; margin-bottom: 10px;")
        form_layout.addWidget(form_header)
        
        form_subheader = QLabel("Sign in to your account")
        form_subheader.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_subheader.setFont(QFont("Segoe UI", 14))
        form_subheader.setStyleSheet("color: #666; margin-bottom: 30px;")
        form_layout.addWidget(form_subheader)
        
        # Email Input
        email_label = QLabel("Email Address")
        email_label.setStyleSheet("color: #333; font-weight: bold; margin-bottom: 5px;")
        form_layout.addWidget(email_label)
        
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Enter your email")
        self.email_input.setMinimumHeight(50)
        self.email_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                padding: 0 15px;
                font-size: 14px;
                background: white;
            }
            QLineEdit:focus {
                border-color: #667eea;
                background: #f8f9ff;
            }
        """)
        form_layout.addWidget(self.email_input)
        
        # Password Input
        password_label = QLabel("Password")
        password_label.setStyleSheet("color: #333; font-weight: bold; margin-top: 15px; margin-bottom: 5px;")
        form_layout.addWidget(password_label)
        
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter your password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(50)
        self.password_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                padding: 0 15px;
                font-size: 14px;
                background: white;
            }
            QLineEdit:focus {
                border-color: #667eea;
                background: #f8f9ff;
            }
        """)
        self.password_input.returnPressed.connect(self.login)
        form_layout.addWidget(self.password_input)
        
        # Login Button
        self.login_btn = ModernButton("Sign In")
        self.login_btn.setMinimumHeight(55)
        self.login_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #667eea, stop:1 #764ba2);
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 16px;
                font-weight: bold;
                transition: all 0.3s;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5a6fd8, stop:1 #6a4190);
                transform: scale(1.02);
            }
            QPushButton:pressed {
                transform: scale(0.98);
            }
        """)
        self.login_btn.clicked.connect(self.login)
        form_layout.addWidget(self.login_btn)
        
        # Status Label
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("margin-top: 15px; color: #d32f2f; font-size: 13px;")
        form_layout.addWidget(self.status_label)
        
        # # Demo Credentials
        # demo_frame = QFrame()
        # demo_frame.setStyleSheet("""
        #     background: #f8f9fa;
        #     padding: 20px;
        #     border-radius: 10px;
        #     margin-top: 30px;
        #     border: 1px solid #e9ecef;
        # """)
        # demo_layout = QVBoxLayout()
        
        # demo_title = QLabel("Demo Credentials:")
        # demo_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        # demo_title.setStyleSheet("color: #333; margin-bottom: 10px;")
        # demo_layout.addWidget(demo_title)
        
        # credentials = [
        #     "👑 Admin: admin@kmrl.in / Admin@123",
        #     "👥 HR: hr@kmrl.in / Hr@123",
        #     "🔧 Engineering: eng@kmrl.in / Eng@123",
        #     "📦 Procurement: proc@kmrl.in / Proc@123",
        #     "💰 Finance: fin@kmrl.in / Fin@123",
        #     "⚖️ Legal: legal@kmrl.in / Legal@123",
        #     "🚇 Operations: ops@kmrl.in / Ops@123"
        # ]
        
        # for cred in credentials:
        #     label = QLabel(f"• {cred}")
        #     label.setStyleSheet("color: #555; font-size: 11px; margin: 2px 0;")
        #     demo_layout.addWidget(label)
        
        # demo_frame.setLayout(demo_layout)
        # form_layout.addWidget(demo_frame)
        
        form_container.setLayout(form_layout)
        right_layout.addWidget(form_container)
        right_widget.setLayout(right_layout)
        
        # Add widgets to main layout
        main_layout.addWidget(left_widget, 1)
        main_layout.addWidget(right_widget, 1)
        
        self.setLayout(main_layout)
    
    def login(self):
        email = self.email_input.text()
        password = self.password_input.text()
        
        if not email or not password:
            self.status_label.setText("⚠ Please enter email and password")
            self.status_label.setStyleSheet("color: #d32f2f; margin-top: 15px; font-size: 13px;")
            return
        
        self.login_btn.setEnabled(False)
        self.login_btn.setText("Signing in...")
        self.status_label.setText("🔄 Authenticating...")
        self.status_label.setStyleSheet("color: #667eea; margin-top: 15px; font-size: 13px;")
        
        data = {"email": email, "password": password}
        self.worker = APIWorker("/auth/login", "POST", data)
        self.worker.finished.connect(self.on_login_success)
        self.worker.error.connect(self.on_login_error)
        self.worker.start()
    
    def on_login_success(self, result):
        self.login_btn.setEnabled(True)
        self.login_btn.setText("Sign In")
        self.login_success.emit(result['user'], result['access_token'])
    
    def on_login_error(self, error):
        self.login_btn.setEnabled(True)
        self.login_btn.setText("Sign In")
        self.status_label.setText(f"❌ {error}")
        self.status_label.setStyleSheet("color: #d32f2f; margin-top: 15px; font-size: 13px;")

class DocumentCard(QFrame):
    """Enhanced document card with modern design"""
    view_clicked = pyqtSignal(int)
    forward_clicked = pyqtSignal(int)
    annotate_clicked = pyqtSignal(int)
    view_file_clicked = pyqtSignal(int)
    
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.init_ui()
    
    def init_ui(self):
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            DocumentCard {
                background: white;
                border-radius: 15px;
                padding: 20px;
                margin: 8px;
                border: 1px solid #e0e0e0;
                transition: all 0.3s ease;
            }
            DocumentCard:hover {
                transform: translateY(-3px);
                box-shadow: 0 8px 25px rgba(0,0,0,0.15);
                border-color: #667eea;
            }
        """)
        
        layout = QHBoxLayout()
        layout.setSpacing(15)
        
        # Document icon
        icon_label = QLabel("📄")
        icon_label.setStyleSheet("font-size: 24px;")
        layout.addWidget(icon_label)
        
        # Document info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(8)
        
        title = QLabel(f"{self.doc['title']}")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #2c3e50; margin-bottom: 5px;")
        title.setWordWrap(True)
        info_layout.addWidget(title)
        
        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(15)
        
        from_dept = QLabel(f"👤 {self.doc['uploader_department']}")
        from_dept.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        meta_layout.addWidget(from_dept)
        
        date = QLabel(f"📅 {self.doc['created_at'][:10]}")
        date.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        meta_layout.addWidget(date)
        
        meta_layout.addStretch()
        info_layout.addLayout(meta_layout)
        
        desc = QLabel(self.doc['description'][:120] + "..." if len(self.doc['description']) > 120 else self.doc['description'])
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #34495e; font-size: 13px; line-height: 1.4;")
        info_layout.addWidget(desc)
        
        # Classification and urgency row
        classification_layout = QHBoxLayout()
        classification_layout.setSpacing(10)
        
        # Document classification
        if self.doc.get('classification'):
            classification_label = QLabel(f"🏷 {self.doc['classification']}")
            classification_label.setStyleSheet("""
                background: #e3f2fd;
                color: #1976d2;
                padding: 4px 8px;
                border-radius: 12px;
                font-size: 11px;
                font-weight: bold;
            """)
            classification_layout.addWidget(classification_label)
        
        # Urgency level
        if self.doc.get('urgency_level'):
            urgency_color = {
                'high': '#f44336',
                'medium': '#ff9800', 
                'low': '#4caf50'
            }.get(self.doc['urgency_level'], '#9e9e9e')
            
            urgency_icon = {
                'high': '🔴',
                'medium': '🟡',
                'low': '🟢'
            }.get(self.doc['urgency_level'], '⚪')
            
            urgency_label = QLabel(f"{urgency_icon} {self.doc['urgency_level'].title()}")
            urgency_label.setStyleSheet(f"""
                background: {urgency_color}20;
                color: {urgency_color};
                padding: 4px 8px;
                border-radius: 12px;
                font-size: 11px;
                font-weight: bold;
            """)
            classification_layout.addWidget(urgency_label)
        
        classification_layout.addStretch()
        info_layout.addLayout(classification_layout)
        
        recipients = QLabel(f"🎯 To: {', '.join(self.doc['receiving_departments'])}")
        recipients.setStyleSheet("color: #667eea; font-size: 12px; font-weight: bold;")
        info_layout.addWidget(recipients)
        
        layout.addLayout(info_layout, 4)
        
        # Action buttons
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(8)
        
        view_btn = ModernButton("👁 View")
        view_btn.setMinimumHeight(40)
        view_btn.setStyleSheet("""
            QPushButton {
                background: #3498db;
                color: white;
                border-radius: 8px;
                font-weight: bold;
                font-size: 12px;
                transition: all 0.3s;
            }
            QPushButton:hover {
                background: #2980b9;
                transform: scale(1.05);
            }
        """)
        view_btn.clicked.connect(lambda: self.view_clicked.emit(self.doc['id']))
        btn_layout.addWidget(view_btn)
        
        forward_btn = ModernButton("➡ Forward")
        forward_btn.setMinimumHeight(40)
        forward_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #27ae60, stop:1 #2ecc71);
                color: white;
                border-radius: 8px;
                font-weight: bold;
                font-size: 12px;
                transition: all 0.3s;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #229954, stop:1 #27ae60);
                transform: scale(1.05);
            }
        """)
        forward_btn.clicked.connect(lambda: self.forward_clicked.emit(self.doc['id']))
        btn_layout.addWidget(forward_btn)
        
        annotate_btn = ModernButton("💬 Annotate")
        annotate_btn.setMinimumHeight(40)
        annotate_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9c27b0, stop:1 #e91e63);
                color: white;
                border-radius: 8px;
                font-weight: bold;
                font-size: 12px;
                transition: all 0.3s;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7b1fa2, stop:1 #c2185b);
                transform: scale(1.05);
            }
        """)
        annotate_btn.clicked.connect(lambda: self.annotate_clicked.emit(self.doc['id']))
        btn_layout.addWidget(annotate_btn)
        
        view_file_btn = ModernButton("👁 View File")
        view_file_btn.setMinimumHeight(40)
        view_file_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff9800, stop:1 #f57c00);
                color: white;
                border-radius: 8px;
                font-weight: bold;
                font-size: 12px;
                transition: all 0.3s;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f57c00, stop:1 #ef6c00);
                transform: scale(1.05);
            }
        """)
        view_file_btn.clicked.connect(lambda: self.view_file_clicked.emit(self.doc['id']))
        btn_layout.addWidget(view_file_btn)
        
        layout.addLayout(btn_layout, 1)
        
        self.setLayout(layout)
        self.setMinimumHeight(140)

class DocumentViewerWidget(QWidget):
    """Simple document viewer for PDFs, images, and text files"""
    go_back = pyqtSignal()
    
    def __init__(self, doc_id, token):
        super().__init__()
        self.doc_id = doc_id
        self.token = token
        self.doc = None
        self.workers = []
        self.init_ui()
        self.load_document()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Header with back button
        header_layout = QHBoxLayout()
        back_btn = QPushButton("← Back")
        back_btn.setMaximumWidth(100)
        back_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
            padding: 10px;
        """)
        back_btn.clicked.connect(self.go_back.emit)
        header_layout.addWidget(back_btn)
        
        self.title_label = QLabel("Loading...")
        self.title_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: #1a73e8;")
        header_layout.addWidget(self.title_label, 1)
        
        layout.addLayout(header_layout)
        
        # Viewer area
        self.viewer_stack = QStackedWidget()
        layout.addWidget(self.viewer_stack)
        
        self.setLayout(layout)
    
    def load_document(self):
        worker = APIWorker(f"/uploads/{self.doc_id}", token=self.token)
        self.workers.append(worker)
        worker.finished.connect(self.setup_viewer)
        worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        worker.start()
    
    def setup_viewer(self, doc):
        self.doc = doc
        self.title_label.setText(f"📄 {doc['title']}")
        
        file_type = doc['file_type'].lower()
        file_path = doc['file_path']
        
        if file_type == 'pdf':
            self.setup_pdf_viewer(file_path)
        elif file_type in ['jpg', 'jpeg', 'png']:
            self.setup_image_viewer(file_path)
        elif file_type == 'docx':
            self.setup_text_viewer(doc)
        else:
            self.setup_unsupported_viewer()
    
    def setup_pdf_viewer(self, file_path):
        try:
            # Use web engine to display PDF
            web_view = QWebEngineView()
            web_view.load(QUrl.fromLocalFile(file_path))
            self.viewer_stack.addWidget(web_view)
            self.viewer_stack.setCurrentWidget(web_view)
        except Exception as e:
            self.setup_text_fallback(f"PDF Viewer Error: {str(e)}\n\nFile: {file_path}")
    
    def setup_image_viewer(self, file_path):
        try:
            image_widget = QWidget()
            layout = QVBoxLayout()
            
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)
            scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            image_label = QLabel()
            pixmap = QPixmap(file_path)
            
            # Scale image to fit while maintaining aspect ratio
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(800, 600, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                image_label.setPixmap(scaled_pixmap)
                image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            else:
                image_label.setText("Failed to load image")
                image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                image_label.setStyleSheet("color: #666; font-size: 16px; padding: 50px;")
            
            scroll_area.setWidget(image_label)
            layout.addWidget(scroll_area)
            
            image_widget.setLayout(layout)
            self.viewer_stack.addWidget(image_widget)
            self.viewer_stack.setCurrentWidget(image_widget)
            
        except Exception as e:
            self.setup_text_fallback(f"Image Viewer Error: {str(e)}\n\nFile: {file_path}")
    
    def setup_text_viewer(self, doc):
        text_widget = QWidget()
        layout = QVBoxLayout()
        
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        
        # Show document content
        content = f"Title: {doc['title']}\n\n"
        content += f"Description: {doc['description']}\n\n"
        content += f"Uploaded by: {doc['uploader_department']}\n"
        content += f"Date: {doc['created_at'][:10]}\n\n"
        
        if doc.get('summary_en'):
            content += f"AI Summary:\n{doc['summary_en']}\n\n"
        
        content += f"File: {doc['file_path']}\n"
        content += "Note: Full document content extraction not available for DOCX files in this viewer."
        
        text_edit.setPlainText(content)
        text_edit.setStyleSheet("""
            background: white;
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            padding: 15px;
            font-size: 14px;
            line-height: 1.6;
        """)
        
        layout.addWidget(text_edit)
        text_widget.setLayout(layout)
        
        self.viewer_stack.addWidget(text_widget)
        self.viewer_stack.setCurrentWidget(text_widget)
    
    def setup_text_fallback(self, error_message):
        error_widget = QWidget()
        layout = QVBoxLayout()
        
        error_label = QLabel(error_message)
        error_label.setWordWrap(True)
        error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        error_label.setStyleSheet("""
            color: #666;
            font-size: 14px;
            padding: 50px;
            background: #f8f9fa;
            border-radius: 8px;
            border: 2px dashed #ddd;
        """)
        
        layout.addWidget(error_label)
        error_widget.setLayout(layout)
        
        self.viewer_stack.addWidget(error_widget)
        self.viewer_stack.setCurrentWidget(error_widget)
    
    def setup_unsupported_viewer(self):
        self.setup_text_fallback("File type not supported for viewing.\n\nSupported formats: PDF, JPG, PNG, DOCX")
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class SearchFilterWidget(QWidget):
    """Widget for advanced document search and filtering"""
    search_requested = pyqtSignal(dict)
    
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)
        
        # Header
        header = QLabel("🔍 Advanced Search & Filters")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("color: #333; margin-bottom: 10px;")
        layout.addWidget(header)
        
        # Search form
        form_container = QWidget()
        form_container.setStyleSheet("""
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        """)
        form_layout = QVBoxLayout()
        
        # Text search
        text_label = QLabel("Text Search")
        text_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        form_layout.addWidget(text_label)
        
        self.text_search = QLineEdit()
        self.text_search.setPlaceholderText("Search in title, description, or summary...")
        self.text_search.setMinimumHeight(40)
        self.text_search.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 8px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.text_search)
        
        # Filters row
        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(15)
        
        # Department filter
        dept_layout = QVBoxLayout()
        dept_label = QLabel("Department")
        dept_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        dept_layout.addWidget(dept_label)
        
        self.dept_filter = QComboBox()
        departments = ["All Departments", "HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"]
        self.dept_filter.addItems(departments)
        self.dept_filter.setMinimumHeight(40)
        self.dept_filter.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 8px;
            font-size: 14px;
        """)
        dept_layout.addWidget(self.dept_filter)
        filters_layout.addLayout(dept_layout)
        
        # Document type filter
        type_layout = QVBoxLayout()
        type_label = QLabel("Document Type")
        type_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        type_layout.addWidget(type_label)
        
        self.type_filter = QComboBox()
        self.type_filter.addItems(["All Types", "Incoming", "Outgoing"])
        self.type_filter.setMinimumHeight(40)
        self.type_filter.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 8px;
            font-size: 14px;
        """)
        type_layout.addWidget(self.type_filter)
        filters_layout.addLayout(type_layout)
        
        # Urgency filter
        urgency_layout = QVBoxLayout()
        urgency_label = QLabel("Urgency Level")
        urgency_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        urgency_layout.addWidget(urgency_label)
        
        self.urgency_filter = QComboBox()
        self.urgency_filter.addItems(["All Levels", "High", "Medium", "Low"])
        self.urgency_filter.setMinimumHeight(40)
        self.urgency_filter.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 8px;
            font-size: 14px;
        """)
        urgency_layout.addWidget(self.urgency_filter)
        filters_layout.addLayout(urgency_layout)
        
        form_layout.addLayout(filters_layout)
        
        # Date filters
        date_layout = QHBoxLayout()
        date_layout.setSpacing(15)
        
        # From date
        from_layout = QVBoxLayout()
        from_label = QLabel("From Date")
        from_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        from_layout.addWidget(from_label)
        
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("dd-MM-yyyy")
        self.from_date.setDate(QDate.currentDate())
        self.from_date.setMinimumHeight(40)
        calendar = self.from_date.calendarWidget()
        calendar.setMinimumSize(320, 240)
        calendar.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        calendar.setGridVisible(True)
        calendar.setContentsMargins(0, 0, 0, 0)
        calendar.layout().setContentsMargins(0, 0, 0, 0)
        calendar.layout().setSpacing(0)
        self.from_date.setStyleSheet("""
            QDateEdit {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
                background: white;
                color: #212529;
            }
            QDateEdit:focus {
                border-color: #667eea;
                background: #f8f9ff;
                color: #212529;
            }
            QDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: center right;
                border-left: 1px solid #e0e0e0;
                border-top-right-radius: 8px;
                border-bottom-right-radius: 8px;
                background: #f1f3f4;
            }
            QDateEdit::down-arrow {
                image: none;
                border: none;
                width: 0px;
                height: 0px;
            }
            QCalendarWidget {
                background-color: white;
                border: 1px solid #d0d0d0;
                border-radius: 8px;
                padding: 0px;
                margin: 0px;
            }
            QCalendarWidget QAbstractItemView {
                background-color: white;
                color: #212529;
                selection-background-color: #667eea;
                selection-color: white;
                border: none;
                margin: 0px;
                padding: 0px;
                outline: none;
                font-size: 13px;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #667eea;
                color: white;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 5px 0;
                margin: 0;
            }
            QCalendarWidget QToolButton#qt_calendar_monthbutton,
            QCalendarWidget QToolButton#qt_calendar_yearbutton {
                color: white;
                font-weight: bold;
                background: transparent;
                border: none;
                font-size: 14px;
                padding: 2px 6px;
            }
            QCalendarWidget QToolButton#qt_calendar_prevmonth,
            QCalendarWidget QToolButton#qt_calendar_nextmonth {
                background-color: #1a73e8;
                color: white;
                border: none;
                font-size: 16px;
                padding: 4px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 24px;
                min-height: 24px;
            }
            QCalendarWidget QToolButton#qt_calendar_prevmonth:hover,
            QCalendarWidget QToolButton#qt_calendar_nextmonth:hover {
                background-color: #1557b0;
                border-radius: 4px;
            }
            QCalendarWidget QMenu {
                background-color: white;
                color: #212529;
                border: 1px solid #d0d0d0;
                selection-background-color: #667eea;
                selection-color: white;
                font-size: 13px;
                border-radius: 4px;
            }
            QCalendarWidget QMenu::item {
                padding: 4px 10px;
                background: transparent;
            }
            QCalendarWidget QMenu::item:selected {
                background-color: #667eea;
                color: white;
                border-radius: 4px;
            }
            QCalendarWidget QSpinBox {
                background-color: white;
                color: #212529;
                border: 1px solid #d0d0d0;
                border-radius: 4px;
                padding: 2px 4px;
                font-size: 13px;
            }
            QCalendarWidget QSpinBox::up-button,
            QCalendarWidget QSpinBox::down-button {
                width: 16px;
                border: none;
                background: #f1f3f4;
                border-radius: 3px;
            }
            QCalendarWidget QSpinBox::up-button:hover,
            QCalendarWidget QSpinBox::down-button:hover {
                background: #667eea;
            }
            QCalendarWidget QSpinBox::up-arrow,
            QCalendarWidget QSpinBox::down-arrow {
                width: 6px;
                height: 6px;
            }
            QCalendarWidget QSpinBox::up-arrow {
                image: url(:/qt-project.org/styles/commonstyle/images/up_arrow.png);
            }
            QCalendarWidget QSpinBox::down-arrow {
                image: url(:/qt-project.org/styles/commonstyle/images/down_arrow.png);
            }
        """)
        # Add calendar icon button
        from_btn_layout = QHBoxLayout()
        from_btn_layout.addWidget(self.from_date)
        from_layout.addLayout(from_btn_layout)
        date_layout.addLayout(from_layout)
        
        # To date
        to_layout = QVBoxLayout()
        to_label = QLabel("To Date")
        to_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        to_layout.addWidget(to_label)
        
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("dd-MM-yyyy")
        self.to_date.setDate(QDate.currentDate())
        self.to_date.setMinimumHeight(40)
        calendar = self.to_date.calendarWidget()
        calendar.setMinimumSize(320, 240)
        calendar.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        calendar.setGridVisible(True)
        calendar.setContentsMargins(0, 0, 0, 0)
        calendar.layout().setContentsMargins(0, 0, 0, 0)
        calendar.layout().setSpacing(0)
        self.to_date.setStyleSheet("""
            QDateEdit {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
                background: white;
                color: #212529;
            }
            QDateEdit:focus {
                border-color: #667eea;
                background: #f8f9ff;
                color: #212529;
            }
            QDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: center right;
                border-left: 1px solid #e0e0e0;
                border-top-right-radius: 8px;
                border-bottom-right-radius: 8px;
                background: #f1f3f4;
            }
            QDateEdit::down-arrow {
                image: none;
                border: none;
                width: 0px;
                height: 0px;
            }
            QCalendarWidget {
                background-color: white;
                border: 1px solid #d0d0d0;
                border-radius: 8px;
                padding: 0px;
                margin: 0px;
            }
            QCalendarWidget QAbstractItemView {
                background-color: white;
                color: #212529;
                selection-background-color: #667eea;
                selection-color: white;
                border: none;
                margin: 0px;
                padding: 0px;
                outline: none;
                font-size: 13px;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #667eea;
                color: white;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 5px 0;
                margin: 0;
            }
            QCalendarWidget QToolButton#qt_calendar_monthbutton,
            QCalendarWidget QToolButton#qt_calendar_yearbutton {
                color: white;
                font-weight: bold;
                background: transparent;
                border: none;
                font-size: 14px;
                padding: 2px 6px;
            }
            QCalendarWidget QToolButton#qt_calendar_prevmonth,
            QCalendarWidget QToolButton#qt_calendar_nextmonth {
                background-color: #1a73e8;
                color: white;
                border: none;
                font-size: 16px;
                padding: 4px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 24px;
                min-height: 24px;
            }
            QCalendarWidget QToolButton#qt_calendar_prevmonth:hover,
            QCalendarWidget QToolButton#qt_calendar_nextmonth:hover {
                background-color: #1557b0;
                border-radius: 4px;
            }
            QCalendarWidget QMenu {
                background-color: white;
                color: #212529;
                border: 1px solid #d0d0d0;
                selection-background-color: #667eea;
                selection-color: white;
                font-size: 13px;
                border-radius: 4px;
            }
            QCalendarWidget QMenu::item {
                padding: 4px 10px;
                background: transparent;
            }
            QCalendarWidget QMenu::item:selected {
                background-color: #667eea;
                color: white;
                border-radius: 4px;
            }
            QCalendarWidget QSpinBox {
                background-color: white;
                color: #212529;
                border: 1px solid #d0d0d0;
                border-radius: 4px;
                padding: 2px 4px;
                font-size: 13px;
            }
            QCalendarWidget QSpinBox::up-button,
            QCalendarWidget QSpinBox::down-button {
                width: 16px;
                border: none;
                background: #f1f3f4;
                border-radius: 3px;
            }
            QCalendarWidget QSpinBox::up-button:hover,
            QCalendarWidget QSpinBox::down-button:hover {
                background: #667eea;
            }
            QCalendarWidget QSpinBox::up-arrow,
            QCalendarWidget QSpinBox::down-arrow {
                width: 6px;
                height: 6px;
            }
            QCalendarWidget QSpinBox::up-arrow {
                image: url(:/qt-project.org/styles/commonstyle/images/up_arrow.png);
            }
            QCalendarWidget QSpinBox::down-arrow {
                image: url(:/qt-project.org/styles/commonstyle/images/down_arrow.png);
            }
        """)
        # Add calendar icon button
        to_btn_layout = QHBoxLayout()
        to_btn_layout.addWidget(self.to_date)
        to_layout.addLayout(to_btn_layout)
        date_layout.addLayout(to_layout)
        
        form_layout.addLayout(date_layout)
        
        # Action buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(0)
        
        search_btn = QPushButton("🔍 Search Documents")
        search_btn.setMinimumHeight(45)
        search_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1a73e8, stop:1 #4285f4);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                padding: 8px 16px;
                margin: 2px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1557b0, stop:1 #3367d6);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1245a3, stop:1 #2b5ce6);
            }
        """)
        search_btn.clicked.connect(self.perform_search)
        buttons_layout.addWidget(search_btn)
        
        clear_btn = QPushButton("🗑 Clear Filters")
        clear_btn.setMinimumHeight(45)
        clear_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                color: #333;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                padding: 8px 16px;
                margin: 2px;
                border: none;
            }
            QPushButton:hover {
                background: #e8eaed;
                color: #1a73e8;
            }
            QPushButton:pressed {
                background: #dadce0;
            }
        """)
        clear_btn.clicked.connect(self.clear_filters)
        buttons_layout.addWidget(clear_btn)
        
        form_layout.addLayout(buttons_layout)
        
        form_container.setLayout(form_layout)
        layout.addWidget(form_container)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def perform_search(self):
        filters = {
            'search': self.text_search.text().strip() if self.text_search.text().strip() else None,
            'department': self.dept_filter.currentText() if self.dept_filter.currentText() != "All Departments" else None,
            'doc_type': self.type_filter.currentText() if self.type_filter.currentText() != "All Types" else None,
            'urgency': self.urgency_filter.currentText().lower() if self.urgency_filter.currentText() != "All Levels" else None,
            'date_from': self.from_date.date().toString("yyyy-MM-dd") if self.from_date.date().isValid() else None,
            'date_to': self.to_date.date().toString("yyyy-MM-dd") if self.to_date.date().isValid() else None
        }
        
        self.search_requested.emit(filters)
    
    def clear_filters(self):
        self.text_search.clear()
        self.dept_filter.setCurrentIndex(0)
        self.type_filter.setCurrentIndex(0)
        self.urgency_filter.setCurrentIndex(0)
        self.from_date.setDate(QDate.currentDate().addMonths(-2))
        self.to_date.setDate(QDate.currentDate())
        self.from_date.clear()
        self.to_date.clear()
        
        # Emit empty search to show all documents
        self.search_requested.emit({})

class DashboardWidget(QWidget):
    """Enhanced dashboard with modern design"""
    view_document = pyqtSignal(int)
    forward_document = pyqtSignal(int)
    annotate_document = pyqtSignal(int)
    view_file = pyqtSignal(int)
    
    def __init__(self, user, token):
        super().__init__()
        self.user = user
        self.token = token
        self.workers = []
        self.current_filters = {}
        self.init_ui()
        self.load_documents()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Header with stats
        header_widget = QWidget()
        header_widget.setStyleSheet("background: white; border-radius: 15px; padding: 20px;")
        header_layout = QHBoxLayout()
        
        # Welcome section
        welcome_layout = QVBoxLayout()
        welcome_title = QLabel(f"Welcome back, {self.user['name']}!")
        welcome_title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        welcome_title.setStyleSheet("color: #2c3e50;")
        welcome_layout.addWidget(welcome_title)
        
        welcome_subtitle = QLabel(f"Here's what's happening in your {self.user['department']} department")
        welcome_subtitle.setFont(QFont("Segoe UI", 14))
        welcome_subtitle.setStyleSheet("color: #7f8c8d;")
        welcome_layout.addWidget(welcome_subtitle)
        
        header_layout.addLayout(welcome_layout, 2)
        
        # Stats cards
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(15)
        
        # Refresh card
        refresh_card = QFrame()
        refresh_card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #667eea, stop:1 #764ba2);
                border-radius: 12px;
                padding: 15px;
            }
        """)
        refresh_layout = QVBoxLayout()
        refresh_btn = ModernButton("🔄 Refresh")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.2);
                color: white;
                border: 1px solid rgba(255,255,255,0.3);
                border-radius: 8px;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background: rgba(255,255,255,0.3);
            }
        """)
        refresh_btn.clicked.connect(self.load_documents)
        refresh_layout.addWidget(refresh_btn)
        refresh_card.setLayout(refresh_layout)
        stats_layout.addWidget(refresh_card)
        
        header_layout.addLayout(stats_layout, 1)
        header_widget.setLayout(header_layout)
        layout.addWidget(header_widget)
        
        # Main content with search and documents
        main_content = QHBoxLayout()
        main_content.setSpacing(20)
        
        # Left side - Search filters
        search_widget = SearchFilterWidget(self.user)
        search_widget.search_requested.connect(self.apply_filters)
        search_widget.setMaximumWidth(400)
        main_content.addWidget(search_widget)
        
        # Right side - Document section
        doc_section_widget = QWidget()
        doc_section = QVBoxLayout()
        doc_section.setSpacing(10)
        
        section_header = QHBoxLayout()
        section_title = QLabel("📥 Document Inbox")
        section_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        section_title.setStyleSheet("color: #2c3e50;")
        section_header.addWidget(section_title)
        
        self.doc_count_label = QLabel("Loading...")
        self.doc_count_label.setStyleSheet("color: #7f8c8d; font-size: 14px;")
        section_header.addWidget(self.doc_count_label)
        section_header.addStretch()
        
        doc_section.addLayout(section_header)
        
        # Document list in scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: #f1f2f6;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #bdc3c7;
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #95a5a6;
            }
        """)
        
        self.scroll_content = QWidget()
        self.doc_layout = QVBoxLayout()
        self.doc_layout.setSpacing(12)
        self.scroll_content.setLayout(self.doc_layout)
        self.scroll.setWidget(self.scroll_content)
        
        doc_section.addWidget(self.scroll)
        doc_section_widget.setLayout(doc_section)
        main_content.addWidget(doc_section_widget, 1)
        
        layout.addLayout(main_content, 1)
        
        self.setLayout(layout)
    
    def apply_filters(self, filters):
        self.current_filters = filters
        self.load_documents()
    
    def load_documents(self):
        # Build query parameters from filters
        params = {}
        for key, value in self.current_filters.items():
            if value is not None:
                params[key] = value
        
        # Create endpoint with query parameters
        endpoint = "/documents/list"
        if params:
            query_string = "&".join([f"{k}={v}" for k, v in params.items()])
            endpoint += f"?{query_string}"
        
        self.worker = APIWorker(endpoint, token=self.token)
        self.workers.append(self.worker)
        self.worker.finished.connect(self.display_documents)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", f"Failed to load documents: {e}"))
        self.worker.start()
    
    def categorize_documents(self, documents):
        """Categorize documents based on classification and content"""
        categories = {
            'Urgent & High Priority': [],
            'Financial Documents': [],
            'HR & Administrative': [],
            'Technical & Engineering': [],
            'Legal & Compliance': [],
            'Procurement & Contracts': [],
            'Operations & Reports': [],
            'General Communications': []
        }
        
        for doc in documents:
            # Safe handling of potentially None values
            classification = doc.get('classification') or ''
            classification = classification.lower() if classification else ''
            
            title = doc.get('title') or ''
            title = title.lower() if title else ''
            
            description = doc.get('description') or ''
            description = description.lower() if description else ''
            
            urgency = doc.get('urgency_level') or 'medium'
            urgency = urgency.lower() if urgency else 'medium'
            
            # Combined text for keyword matching
            content = f"{title} {description} {classification}".lower()
            
            # Priority categorization (urgent documents go first)
            if urgency == 'high' or any(keyword in content for keyword in ['urgent', 'emergency', 'asap', 'immediate', 'critical']):
                categories['Urgent & High Priority'].append(doc)
            
            # Financial documents
            elif any(keyword in content for keyword in ['finance', 'financial', 'budget', 'invoice', 'payment', 'cost', 'expense', 'revenue', 'accounting', 'audit']):
                categories['Financial Documents'].append(doc)
            
            # HR and Administrative
            elif any(keyword in content for keyword in ['hr', 'human resource', 'employee', 'staff', 'recruitment', 'hiring', 'payroll', 'leave', 'policy', 'admin', 'administrative']):
                categories['HR & Administrative'].append(doc)
            
            # Technical and Engineering
            elif any(keyword in content for keyword in ['technical', 'engineering', 'specification', 'design', 'maintenance', 'construction', 'project', 'blueprint', 'system', 'infrastructure']):
                categories['Technical & Engineering'].append(doc)
            
            # Legal and Compliance
            elif any(keyword in content for keyword in ['legal', 'contract', 'agreement', 'compliance', 'regulation', 'law', 'terms', 'condition', 'clause', 'litigation']):
                categories['Legal & Compliance'].append(doc)
            
            # Procurement and Contracts
            elif any(keyword in content for keyword in ['procurement', 'tender', 'purchase', 'vendor', 'supplier', 'quotation', 'bid', 'sourcing', 'acquisition']):
                categories['Procurement & Contracts'].append(doc)
            
            # Operations and Reports
            elif any(keyword in content for keyword in ['operations', 'operational', 'report', 'analysis', 'performance', 'metrics', 'schedule', 'procedure', 'process', 'workflow']):
                categories['Operations & Reports'].append(doc)
            
            # General Communications (everything else)
            else:
                categories['General Communications'].append(doc)
        
        # Remove empty categories
        return {category: docs for category, docs in categories.items() if docs}
    
    def display_documents(self, docs):
        # Clear existing
        for i in reversed(range(self.doc_layout.count())):
            widget = self.doc_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if docs:
            self.doc_count_label.setText(f"({len(docs)} documents)")
            
            # Categorize documents
            categorized_docs = self.categorize_documents(docs)
            
            if categorized_docs:
                # Display each category as a folder
                for category, category_docs in categorized_docs.items():
                    folder_widget = DocumentFolderWidget(category, category_docs)
                    folder_widget.view_document.connect(self.view_document.emit)
                    folder_widget.forward_document.connect(self.forward_document.emit)
                    folder_widget.annotate_document.connect(self.annotate_document.emit)
                    folder_widget.view_file.connect(self.view_file.emit)
                    self.doc_layout.addWidget(folder_widget)
            
            self.doc_layout.addStretch()
        else:
            self.doc_count_label.setText("(0 documents)")
            no_docs = QLabel("📭 No documents available")
            no_docs.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_docs.setStyleSheet("""
                color: #bdc3c7;
                font-size: 16px;
                padding: 60px;
                background: white;
                border-radius: 15px;
                border: 2px dashed #bdc3c7;
            """)
            self.doc_layout.addWidget(no_docs)
    
    def refresh(self):
        self.load_documents()
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class DocumentFolderWidget(QWidget):
    """Widget that organizes documents by intent/classification"""
    view_document = pyqtSignal(int)
    forward_document = pyqtSignal(int)
    annotate_document = pyqtSignal(int)
    view_file = pyqtSignal(int)
    
    def __init__(self, folder_name, documents):
        super().__init__()
        self.folder_name = folder_name
        self.documents = documents
        self.expanded = False
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 15)
        
        # Folder header (clickable)
        self.header_frame = QFrame()
        self.header_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                           stop:0 #f8f9fa, stop:1 #e9ecef);
                border: 1px solid #dee2e6;
                border-radius: 10px;
                padding: 15px;
                margin: 3px;
            }
            QFrame:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                           stop:0 #e9ecef, stop:1 #dee2e6);
                transform: translateY(-1px);
            }
        """)
        self.header_frame.setCursor(Qt.CursorShape.PointingHandCursor)
        
        header_layout = QHBoxLayout()
        
        # Folder icon and name
        self.expand_icon = QLabel("📁")
        self.expand_icon.setStyleSheet("font-size: 18px; margin-right: 8px;")
        header_layout.addWidget(self.expand_icon)
        
        folder_title = QLabel(f"{self.folder_name}")
        folder_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        folder_title.setStyleSheet("color: #495057;")
        header_layout.addWidget(folder_title, 1)
        
        # Document count badge
        count_badge = QLabel(f"{len(self.documents)}")
        count_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count_badge.setStyleSheet("""
            background: #007bff;
            color: white;
            border-radius: 12px;
            padding: 4px 8px;
            font-size: 12px;
            font-weight: bold;
            min-width: 20px;
        """)
        header_layout.addWidget(count_badge)
        
        # Expand/collapse indicator
        self.expand_indicator = QLabel("▶")
        self.expand_indicator.setStyleSheet("color: #6c757d; font-size: 12px; margin-left: 8px;")
        header_layout.addWidget(self.expand_indicator)
        
        self.header_frame.setLayout(header_layout)
        
        # Make header clickable
        self.header_frame.mousePressEvent = self.toggle_expand
        
        layout.addWidget(self.header_frame)
        
        # Documents container (initially hidden)
        self.docs_container = QWidget()
        self.docs_layout = QVBoxLayout()
        self.docs_layout.setSpacing(8)
        
        # Add documents to container
        for doc in self.documents:
            card = DocumentCard(doc)
            card.view_clicked.connect(self.view_document.emit)
            card.forward_clicked.connect(self.forward_document.emit)
            card.annotate_clicked.connect(self.annotate_document.emit)
            card.view_file_clicked.connect(self.view_file.emit)
            self.docs_layout.addWidget(card)
        
        self.docs_container.setLayout(self.docs_layout)
        self.docs_container.setVisible(False)  # Initially collapsed
        
        layout.addWidget(self.docs_container)
        self.setLayout(layout)
    
    def toggle_expand(self, event):
        self.expanded = not self.expanded
        self.docs_container.setVisible(self.expanded)
        
        if self.expanded:
            self.expand_icon.setText("📂")
            self.expand_indicator.setText("▼")
            self.header_frame.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                               stop:0 #cfe2ff, stop:1 #b6d4fe);
                    border: 2px solid #0d6efd;
                    border-radius: 10px;
                    padding: 15px;
                    margin: 3px;
                }
            """)
        else:
            self.expand_icon.setText("📁")
            self.expand_indicator.setText("▶")
            self.header_frame.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                               stop:0 #f8f9fa, stop:1 #e9ecef);
                    border: 1px solid #dee2e6;
                    border-radius: 10px;
                    padding: 15px;
                    margin: 3px;
                }
                QFrame:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                               stop:0 #e9ecef, stop:1 #dee2e6);
                    transform: translateY(-1px);
                }
            """)

class UploadWidget(QWidget):
    """Upload document view"""
    upload_success = pyqtSignal()
    
    def __init__(self, user, token):
        super().__init__()
        self.user = user
        self.token = token
        self.selected_file = None
        self.workers = []  # Store active workers
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Header
        header = QLabel("📤 Upload Document")
        header.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        header.setStyleSheet("color: #1a73e8; margin: 15px;")
        layout.addWidget(header)
        
        # Form in a scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none; background: #f5f6f5;")
        
        form_widget = QWidget()
        form_widget.setStyleSheet("background: white; padding: 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);")
        form_layout = QVBoxLayout()
        
        # Title
        form_layout.addWidget(QLabel("Document Title *").setStyleSheet("font-weight: bold; color: #333;"))
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Enter document title")
        self.title_input.setMinimumHeight(48)
        self.title_input.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.title_input)
        
        # Description
        form_layout.addWidget(QLabel("Description *").setStyleSheet("font-weight: bold; color: #333; margin-top: 15px;"))
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("Enter document description")
        self.desc_input.setMaximumHeight(150)
        self.desc_input.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.desc_input)
        
        # Departments
        form_layout.addWidget(QLabel("Select Receiving Departments *").setStyleSheet("font-weight: bold; color: #333; margin-top: 15px;"))
        departments = ["HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"]
        available = [d for d in departments if d != self.user["department"]]
        
        self.dept_checkboxes = []
        dept_container = QWidget()
        dept_container.setStyleSheet("background: #f5f6f5; padding: 15px; border-radius: 10px;")
        dept_grid = QVBoxLayout()
        
        for dept in available:
            checkbox = QCheckBox(dept)
            checkbox.setStyleSheet("padding: 8px; font-size: 13px; color: #333;")
            self.dept_checkboxes.append(checkbox)
            dept_grid.addWidget(checkbox)
        
        dept_container.setLayout(dept_grid)
        form_layout.addWidget(dept_container)
        
        # File selection
        form_layout.addWidget(QLabel("Choose File *").setStyleSheet("font-weight: bold; color: #333; margin-top: 15px;"))
        file_layout = QHBoxLayout()
        self.file_label = QLabel("📎 No file selected")
        self.file_label.setStyleSheet("""
            padding: 12px;
            background: #f5f6f5;
            border-radius: 8px;
            font-size: 13px;
            color: #666;
        """)
        file_layout.addWidget(self.file_label, 1)
        
        file_btn = QPushButton("Browse...")
        file_btn.setMaximumWidth(150)
        file_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
        """)
        file_btn.clicked.connect(self.select_file)
        file_layout.addWidget(file_btn)
        form_layout.addLayout(file_layout)
        
        # Upload button
        self.upload_btn = QPushButton("📤 Upload Document")
        self.upload_btn.setMinimumHeight(48)
        self.upload_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1a73e8, stop:1 #4285f4);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                margin-top: 20px;
                padding: 10px 20px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1557b0, stop:1 #3367d6);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1245a3, stop:1 #2b5ce6);
            }
            QPushButton:disabled {
                background: #f1f3f4;
                color: #999;
            }
        """)
        self.upload_btn.clicked.connect(self.upload_document)
        form_layout.addWidget(self.upload_btn)
        
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("margin-top: 15px; font-size: 13px;")
        form_layout.addWidget(self.status_label)
        
        form_layout.addStretch()
        form_widget.setLayout(form_layout)
        scroll.setWidget(form_widget)
        
        layout.addWidget(scroll)
        self.setLayout(layout)
    
    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select File", "",
            "Documents (*.pdf *.docx);;Images (*.jpg *.png);;All Files (*)"
        )
        if file_path:
            self.selected_file = file_path
            filename = file_path.split('/')[-1]
            self.file_label.setText(f"📎 {filename}")
            self.file_label.setStyleSheet("""
                padding: 12px;
                background: #e8f4f8;
                border-radius: 8px;
                color: #1a73e8;
                font-size: 13px;
            """)
            
            # Check for duplicates
            self.check_duplicate()
    
    def check_duplicate(self):
        """Check if the selected file is a duplicate"""
        if not self.selected_file:
            return
            
        try:
            with open(self.selected_file, 'rb') as f:
                files = {'file': f}
                headers = {'Authorization': f'Bearer {self.token}'}
                response = requests.post(f"{API_BASE_URL}/documents/check-duplicate", 
                                       files=files, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                if result['is_duplicate']:
                    # Show duplicate warning
                    existing = result['existing_document']
                    msg = QMessageBox()
                    msg.setIcon(QMessageBox.Icon.Warning)
                    msg.setWindowTitle("Duplicate File Detected")
                    msg.setText("⚠️ This file already exists in the system!")
                    msg.setInformativeText(
                        f"Existing document:\n"
                        f"Title: {existing['title']}\n"
                        f"Uploaded by: {existing['uploaded_by']}\n"
                        f"Date: {existing['uploaded_at'][:10]}\n\n"
                        f"Do you still want to proceed with upload?"
                    )
                    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                    msg.setDefaultButton(QMessageBox.StandardButton.No)
                    
                    if msg.exec() == QMessageBox.StandardButton.No:
                        # Clear the file selection
                        self.selected_file = None
                        self.file_label.setText("📎 No file selected")
                        self.file_label.setStyleSheet("""
                            padding: 12px;
                            background: #f5f6f5;
                            border-radius: 8px;
                            font-size: 13px;
                            color: #666;
                        """)
                        return
                else:
                    # File is unique, show confirmation
                    self.file_label.setText(f"📎 {self.selected_file.split('/')[-1]} ✅ (Unique)")
                    self.file_label.setStyleSheet("""
                        padding: 12px;
                        background: #e8f5e8;
                        border-radius: 8px;
                        color: #2e7d32;
                        font-size: 13px;
                    """)
                    
        except Exception as e:
            print(f"Error checking duplicate: {e}")
            # Don't block upload if duplicate check fails
            pass
    
    def upload_document(self):
        title = self.title_input.text().strip()
        description = self.desc_input.toPlainText().strip()
        selected_depts = [cb.text() for cb in self.dept_checkboxes if cb.isChecked()]
        
        if not all([title, description, selected_depts, self.selected_file]):
            QMessageBox.warning(self, "Validation Error", "Please fill all required fields and select a file")
            return
        
        self.upload_btn.setEnabled(False)
        self.status_label.setText("⏳ Uploading and generating AI summary...")
        self.status_label.setStyleSheet("color: #1a73e8; font-weight: bold; font-size: 13px;")
        
        try:
            # Read file contents before passing to worker
            with open(self.selected_file, 'rb') as f:
                file_content = f.read()
                filename = self.selected_file.split('/')[-1]
            
            # Store file data for the worker
            self.upload_data = {
                "title": title,
                "description": description,
                "receiving_departments": json.dumps(selected_depts),
                "file_content": file_content,
                "filename": filename
            }
            
            # Start upload in background
            self.worker = UploadWorker(self.upload_data, self.token)
            self.workers.append(self.worker)  # Track worker
            self.worker.finished.connect(self.on_upload_success)
            self.worker.error.connect(self.on_upload_error)
            self.worker.start()
        except Exception as e:
            self.upload_btn.setEnabled(True)
            QMessageBox.critical(self, "Error", f"Failed to read file: {str(e)}")
    
    def on_upload_success(self, result):
        self.upload_btn.setEnabled(True)
        
        if result.get('is_duplicate', False):
            # Handle duplicate case
            self.status_label.setText("⚠️ Duplicate file detected - no storage used")
            self.status_label.setStyleSheet("color: #ff9800; font-weight: bold; font-size: 13px;")
            
            existing = result['existing_document']
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("Duplicate Document")
            msg.setText("🔄 This file already exists in the system!")
            msg.setInformativeText(
                f"The system detected that this file content is identical to:\n\n"
                f"📄 {existing['title']}\n"
                f"👤 Uploaded by: {existing['uploaded_by']}\n"
                f"📅 Date: {existing['uploaded_at'][:10]}\n\n"
                f"💾 Storage saved: {result.get('storage_saved', 'Unknown')}\n\n"
                f"No duplicate file was created to save storage space."
            )
            msg.exec()
        else:
            # Handle successful upload
            self.status_label.setText("✅ Document uploaded successfully with AI summary!")
            self.status_label.setStyleSheet("color: #34c759; font-weight: bold; font-size: 13px;")
            
            # Show success message with file info
            msg_text = "✅ Document uploaded successfully with AI summary!"
            if result.get('file_size'):
                msg_text += f"\n📏 File size: {result['file_size'] / 1024:.1f} KB"
            if result.get('file_hash'):
                msg_text += f"\n🔑 File hash: {result['file_hash'][:16]}..."
            
            QMessageBox.information(self, "Success", msg_text)
        
        # Clear form in both cases
        self.title_input.clear()
        self.desc_input.clear()
        for cb in self.dept_checkboxes:
            cb.setChecked(False)
        self.selected_file = None
        self.file_label.setText("📎 No file selected")
        self.file_label.setStyleSheet("""
            padding: 12px;
            background: #f5f6f5;
            border-radius: 8px;
            font-size: 13px;
            color: #666;
        """)
        
        self.upload_success.emit()
    
    def on_upload_error(self, error):
        self.upload_btn.setEnabled(True)
        self.status_label.setText(f"❌ Error: {error}")
        self.status_label.setStyleSheet("color: #d32f2f; font-weight: bold; font-size: 13px;")
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class ViewDocumentWidget(QWidget):
    """View document details"""
    go_back = pyqtSignal()
    show_annotation = pyqtSignal(int)
    
    def __init__(self, doc_id, token):
        super().__init__()
        self.doc_id = doc_id
        self.token = token
        self.doc = None
        self.workers = []  # Store active workers
        self.init_ui()
        self.load_document()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Back button
        back_btn = QPushButton("← Back to Dashboard")
        back_btn.setMaximumWidth(200)
        back_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
            padding: 10px;
        """)
        back_btn.clicked.connect(self.go_back.emit)
        layout.addWidget(back_btn)
        
        # Scroll area for content
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background: #f5f6f5;")
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout()
        self.content_widget.setLayout(self.content_layout)
        self.scroll.setWidget(self.content_widget)
        
        layout.addWidget(self.scroll)
        self.setLayout(layout)
    
    def load_document(self):
        self.worker = APIWorker(f"/documents/{self.doc_id}", token=self.token)
        self.workers.append(self.worker)  # Track worker
        self.worker.finished.connect(self.display_document)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        self.worker.start()
    
    def display_document(self, doc):
        self.doc = doc
        
        # Clear existing
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # Title and regenerate button
        header_layout = QHBoxLayout()
        title = QLabel(f"📄 {doc['title']}")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setStyleSheet("color: #1a73e8;")
        header_layout.addWidget(title, 1)
        
        regen_btn = QPushButton("🔄 Regenerate Summary")
        regen_btn.setMaximumWidth(200)
        regen_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
        """)
        regen_btn.clicked.connect(self.regenerate_summary)
        header_layout.addWidget(regen_btn)
        
        annotate_btn = QPushButton("💬 Annotations")
        annotate_btn.setMaximumWidth(200)
        annotate_btn.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9c27b0, stop:1 #e91e63);
            color: white;
            border-radius: 8px;
            font-weight: bold;
        """)
        annotate_btn.clicked.connect(self.show_annotations)
        header_layout.addWidget(annotate_btn)
        
        self.content_layout.addLayout(header_layout)
        
        # Document info frame
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin: 15px 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        """)
        info_layout = QVBoxLayout()
        
        meta = QLabel(f"<b>Uploaded by:</b> {doc['uploader_department']} | "
                     f"<b>Date:</b> {doc['created_at'][:10]} | "
                     f"<b>File type:</b> {doc['file_type'].upper()}")
        meta.setStyleSheet("color: #444; margin-bottom: 12px; font-size: 13px;")
        info_layout.addWidget(meta)
        
        recipients = QLabel(f"<b>Recipients:</b> {', '.join(doc['receiving_departments'])}")
        recipients.setStyleSheet("color: #1a73e8; margin-bottom: 12px; font-size: 13px;")
        info_layout.addWidget(recipients)
        
        desc_label = QLabel("<b>Description:</b>")
        desc_label.setStyleSheet("color: #333; font-weight: bold; margin-bottom: 8px;")
        info_layout.addWidget(desc_label)
        
        desc = QLabel(doc['description'])
        desc.setWordWrap(True)
        desc.setStyleSheet("""
            color: #444;
            padding: 12px;
            background: #f5f6f5;
            border-radius: 8px;
            font-size: 13px;
        """)
        info_layout.addWidget(desc)
        
        info_frame.setLayout(info_layout)
        self.content_layout.addWidget(info_frame)
        
        # AI Summary tabs
        if doc.get("summary_en"):
            summary_label = QLabel("🤖 AI-Generated Summary")
            summary_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
            summary_label.setStyleSheet("color: #333; margin: 20px 0 10px 0;")
            self.content_layout.addWidget(summary_label)
            
            tabs = QTabWidget()
            tabs.setStyleSheet("""
                QTabWidget::pane {
                    border: 1px solid #e0e0e0;
                    border-radius: 8px;
                }
                QTabBar::tab {
                    background: #f1f3f4;
                    padding: 12px 24px;
                    border-radius: 8px 8px 0 0;
                    margin-right: 4px;
                }
                QTabBar::tab:selected {
                    background: #1a73e8;
                    color: white;
                }
            """)
            
            # English summary
            en_widget = QWidget()
            en_layout = QVBoxLayout()
            en_text = QTextEdit()
            en_text.setPlainText(doc['summary_en'])
            en_text.setReadOnly(True)
            en_text.setStyleSheet("""
                background: #e8f4f8;
                border: 2px solid #1a73e8;
                border-radius: 8px;
                padding: 12px;
                font-size: 13px;
            """)
            en_layout.addWidget(en_text)
            en_widget.setLayout(en_layout)
            tabs.addTab(en_widget, "🇬🇧 English")
            
            # Malayalam summary
            if doc.get("summary_ml"):
                ml_widget = QWidget()
                ml_layout = QVBoxLayout()
                ml_text = QTextEdit()
                ml_text.setPlainText(doc['summary_ml'])
                ml_text.setReadOnly(True)
                ml_text.setStyleSheet("""
                    background: #e8f4f8;
                    border: 2px solid #1a73e8;
                    border-radius: 8px;
                    padding: 12px;
                    font-size: 13px;
                """)
                ml_layout.addWidget(ml_text)
                ml_widget.setLayout(ml_layout)
                tabs.addTab(ml_widget, "🇮🇳 Malayalam")
            
            self.content_layout.addWidget(tabs)
        else:
            no_summary = QLabel("ℹ No AI summary available for this document")
            no_summary.setStyleSheet("""
                color: #666;
                padding: 20px;
                background: #f5f6f5;
                border-radius: 8px;
                margin: 15px 0;
                font-size: 13px;
            """)
            self.content_layout.addWidget(no_summary)
        
        # Forwarding History
        self.load_history()
        
        self.content_layout.addStretch()
    
    def load_history(self):
        self.history_worker = APIWorker(f"/history/{self.doc_id}", token=self.token)
        self.workers.append(self.history_worker)  # Track worker
        self.history_worker.finished.connect(self.display_history)
        self.history_worker.start()
    
    def display_history(self, history):
        history_label = QLabel("📜 Forwarding History")
        history_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        history_label.setStyleSheet("color: #333; margin: 20px 0 10px 0;")
        self.content_layout.addWidget(history_label)
        
        if history:
            history_frame = QFrame()
            history_frame.setStyleSheet("""
                background: white;
                padding: 20px;
                border-radius: 12px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            """)
            history_layout = QVBoxLayout()
            
            for h in history:
                entry = QLabel(f"✉ From <b>{h['from_department']}</b> → <b>{h['to_department']}</b> "
                             f"on {h['timestamp'][:10]}")
                entry.setStyleSheet("color: #444; padding: 8px 0; font-size: 13px;")
                history_layout.addWidget(entry)
            
            history_frame.setLayout(history_layout)
            self.content_layout.addWidget(history_frame)
        else:
            no_history = QLabel("ℹ No forwarding history yet")
            no_history.setStyleSheet("""
                color: #666;
                padding: 20px;
                background: #f5f6f5;
                border-radius: 8px;
                font-size: 13px;
            """)
            self.content_layout.addWidget(no_history)
    
    def show_annotations(self):
        self.show_annotation.emit(self.doc_id)
    
    def regenerate_summary(self):
        reply = QMessageBox.question(self, "Confirm", 
                                     "Do you want to regenerate the AI summary for this document?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.regen_worker = APIWorker(f"/documents/regenerate-summary/{self.doc_id}", "POST", token=self.token)
            self.workers.append(self.regen_worker)  # Track worker
            self.regen_worker.finished.connect(self.on_regenerate_success)
            self.regen_worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
            self.regen_worker.start()
    
    def on_regenerate_success(self, result):
        QMessageBox.information(self, "Success", "✅ Summary regenerated successfully!")
        self.load_document()
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class AllDocumentsWidget(QWidget):
    """Widget for viewing all documents from the past 60 days across all departments"""
    view_document = pyqtSignal(int)
    forward_document = pyqtSignal(int)
    annotate_document = pyqtSignal(int)
    view_file = pyqtSignal(int)
    
    def __init__(self, user, token):
        super().__init__()
        self.user = user
        self.token = token
        self.workers = []
        self.current_filters = {}
        self.init_ui()
        self.load_documents()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Header
        header_widget = QWidget()
        header_widget.setStyleSheet("background: white; border-radius: 15px; padding: 20px;")
        header_layout = QVBoxLayout()
        
        title = QLabel("📋 All Documents (Past 60 Days)")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #2c3e50;")
        header_layout.addWidget(title)
        
        subtitle = QLabel("View all documents from all departments created in the last 60 days")
        subtitle.setFont(QFont("Segoe UI", 14))
        subtitle.setStyleSheet("color: #7f8c8d;")
        header_layout.addWidget(subtitle)
        
        # Action buttons
        actions_layout = QHBoxLayout()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #667eea, stop:1 #764ba2);
                color: white;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 20px;
                font-size: 14px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5a6fd8, stop:1 #6a4190);
            }
        """)
        refresh_btn.clicked.connect(self.load_documents)
        actions_layout.addWidget(refresh_btn)
        actions_layout.addStretch()
        
        self.doc_count_label = QLabel("Loading...")
        self.doc_count_label.setStyleSheet("color: #7f8c8d; font-size: 14px; font-weight: bold;")
        actions_layout.addWidget(self.doc_count_label)
        
        header_layout.addLayout(actions_layout)
        header_widget.setLayout(header_layout)
        layout.addWidget(header_widget)
        
        # Main content with search and documents
        main_content = QHBoxLayout()
        main_content.setSpacing(20)
        
        # Left side - Search filters
        search_widget = SearchFilterWidget(self.user)
        search_widget.search_requested.connect(self.apply_filters)
        search_widget.setMaximumWidth(400)
        main_content.addWidget(search_widget)
        
        # Right side - Document section
        doc_section_widget = QWidget()
        doc_section = QVBoxLayout()
        doc_section.setSpacing(10)
        
        section_title = QLabel("📄 Recent Documents")
        section_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        section_title.setStyleSheet("color: #2c3e50;")
        doc_section.addWidget(section_title)
        
        # Document list in scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: #f1f2f6;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #bdc3c7;
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #95a5a6;
            }
        """)
        
        self.scroll_content = QWidget()
        self.doc_layout = QVBoxLayout()
        self.doc_layout.setSpacing(12)
        self.scroll_content.setLayout(self.doc_layout)
        self.scroll.setWidget(self.scroll_content)
        
        doc_section.addWidget(self.scroll)
        doc_section_widget.setLayout(doc_section)
        main_content.addWidget(doc_section_widget, 1)
        
        layout.addLayout(main_content, 1)
        self.setLayout(layout)
    
    def apply_filters(self, filters):
        self.current_filters = filters
        self.load_documents()
    
    def load_documents(self):
        from datetime import datetime, timedelta
        
        # Calculate date 60 days ago
        sixty_days_ago = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')
        
        # Build query parameters from filters
        params = {'date_from': sixty_days_ago}
        for key, value in self.current_filters.items():
            if value:
                params[key] = value
        
        # Create endpoint with query parameters
        endpoint = "/documents/list"
        if params:
            query_string = "&".join([f"{k}={v}" for k, v in params.items()])
            endpoint = f"{endpoint}?{query_string}"
        
        self.worker = APIWorker(endpoint, token=self.token)
        self.workers.append(self.worker)
        self.worker.finished.connect(self.display_documents)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", f"Failed to load documents: {e}"))
        self.worker.start()
    
    def display_documents(self, docs):
        # Clear existing
        for i in reversed(range(self.doc_layout.count())):
            widget = self.doc_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if docs:
            self.doc_count_label.setText(f"📊 {len(docs)} documents found")
            for doc in docs:
                card = DocumentCard(doc)
                card.view_clicked.connect(self.view_document.emit)
                card.forward_clicked.connect(self.forward_document.emit)
                card.annotate_clicked.connect(self.annotate_document.emit)
                card.view_file_clicked.connect(self.view_file.emit)
                self.doc_layout.addWidget(card)
            self.doc_layout.addStretch()
        else:
            self.doc_count_label.setText("📊 0 documents found")
            no_docs = QLabel("📭 No documents found for the selected criteria.")
            no_docs.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_docs.setStyleSheet("""
                color: #666;
                padding: 50px;
                background: white;
                border-radius: 15px;
                font-size: 16px;
                border: 2px dashed #ddd;
            """)
            self.doc_layout.addWidget(no_docs)
    
    def refresh(self):
        self.load_documents()
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class ArchiveWidget(QWidget):
    """Widget for viewing archived documents (older than 60 days)"""
    view_document = pyqtSignal(int)
    forward_document = pyqtSignal(int)
    annotate_document = pyqtSignal(int)
    view_file = pyqtSignal(int)
    
    def __init__(self, user, token):
        super().__init__()
        self.user = user
        self.token = token
        self.workers = []
        self.current_filters = {}
        self.init_ui()
        self.load_documents()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Header
        header_widget = QWidget()
        header_widget.setStyleSheet("background: white; border-radius: 15px; padding: 20px;")
        header_layout = QVBoxLayout()
        
        title = QLabel("🗄️ Document Archive")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #2c3e50;")
        header_layout.addWidget(title)
        
        subtitle = QLabel("View archived documents older than 60 days")
        subtitle.setFont(QFont("Segoe UI", 14))
        subtitle.setStyleSheet("color: #7f8c8d;")
        header_layout.addWidget(subtitle)
        
        # Action buttons
        actions_layout = QHBoxLayout()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #95a5a6, stop:1 #7f8c8d);
                color: white;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 20px;
                font-size: 14px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7f8c8d, stop:1 #6c7b7d);
            }
        """)
        refresh_btn.clicked.connect(self.load_documents)
        actions_layout.addWidget(refresh_btn)
        actions_layout.addStretch()
        
        self.doc_count_label = QLabel("Loading...")
        self.doc_count_label.setStyleSheet("color: #7f8c8d; font-size: 14px; font-weight: bold;")
        actions_layout.addWidget(self.doc_count_label)
        
        header_layout.addLayout(actions_layout)
        header_widget.setLayout(header_layout)
        layout.addWidget(header_widget)
        
        # Main content with search and documents
        main_content = QHBoxLayout()
        main_content.setSpacing(20)
        
        # Left side - Search filters
        search_widget = SearchFilterWidget(self.user)
        search_widget.search_requested.connect(self.apply_filters)
        search_widget.setMaximumWidth(400)
        main_content.addWidget(search_widget)
        
        # Right side - Document section
        doc_section_widget = QWidget()
        doc_section = QVBoxLayout()
        doc_section.setSpacing(10)
        
        section_title = QLabel("📚 Archived Documents")
        section_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        section_title.setStyleSheet("color: #2c3e50;")
        doc_section.addWidget(section_title)
        
        # Document list in scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: #f1f2f6;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #bdc3c7;
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #95a5a6;
            }
        """)
        
        self.scroll_content = QWidget()
        self.doc_layout = QVBoxLayout()
        self.doc_layout.setSpacing(12)
        self.scroll_content.setLayout(self.doc_layout)
        self.scroll.setWidget(self.scroll_content)
        
        doc_section.addWidget(self.scroll)
        doc_section_widget.setLayout(doc_section)
        main_content.addWidget(doc_section_widget, 1)
        
        layout.addLayout(main_content, 1)
        self.setLayout(layout)
    
    def apply_filters(self, filters):
        self.current_filters = filters
        self.load_documents()
    
    def load_documents(self):
        from datetime import datetime, timedelta
        
        # Calculate date 60 days ago
        sixty_days_ago = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')
        
        # Build query parameters from filters
        params = {'date_to': sixty_days_ago}
        for key, value in self.current_filters.items():
            if value:
                params[key] = value
        
        # Create endpoint with query parameters
        endpoint = "/documents/list"
        if params:
            query_string = "&".join([f"{k}={v}" for k, v in params.items()])
            endpoint = f"{endpoint}?{query_string}"
        
        self.worker = APIWorker(endpoint, token=self.token)
        self.workers.append(self.worker)
        self.worker.finished.connect(self.display_documents)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", f"Failed to load documents: {e}"))
        self.worker.start()
    
    def display_documents(self, docs):
        # Clear existing
        for i in reversed(range(self.doc_layout.count())):
            widget = self.doc_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if docs:
            self.doc_count_label.setText(f"📊 {len(docs)} archived documents found")
            for doc in docs:
                card = DocumentCard(doc)
                card.view_clicked.connect(self.view_document.emit)
                card.forward_clicked.connect(self.forward_document.emit)
                card.annotate_clicked.connect(self.annotate_document.emit)
                card.view_file_clicked.connect(self.view_file.emit)
                self.doc_layout.addWidget(card)
            self.doc_layout.addStretch()
        else:
            self.doc_count_label.setText("📊 0 archived documents found")
            no_docs = QLabel("🗃️ No archived documents found for the selected criteria.")
            no_docs.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_docs.setStyleSheet("""
                color: #666;
                padding: 50px;
                background: white;
                border-radius: 15px;
                font-size: 16px;
                border: 2px dashed #ddd;
            """)
            self.doc_layout.addWidget(no_docs)
    
    def refresh(self):
        self.load_documents()
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class AnnotationWidget(QWidget):
    """Widget for managing document annotations"""
    go_back = pyqtSignal()
    
    def __init__(self, doc_id, token, user):
        super().__init__()
        self.doc_id = doc_id
        self.token = token
        self.user = user
        self.doc = None
        self.workers = []
        self.init_ui()
        self.load_document()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Back button
        back_btn = QPushButton("← Back to Document")
        back_btn.setMaximumWidth(200)
        back_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
            padding: 10px;
        """)
        back_btn.clicked.connect(self.go_back.emit)
        layout.addWidget(back_btn)
        
        # Scroll area for content
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: #f1f2f6;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #bdc3c7;
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #95a5a6;
            }
        """)
        
        self.scroll_content = QWidget()
        self.content_layout = QVBoxLayout()
        self.scroll_content.setLayout(self.content_layout)
        self.scroll.setWidget(self.scroll_content)
        
        layout.addWidget(self.scroll)
        self.setLayout(layout)
    
    def load_document(self):
        self.worker = APIWorker(f"/documents/{self.doc_id}", token=self.token)
        self.workers.append(self.worker)
        self.worker.finished.connect(self.display_annotations)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        self.worker.start()
    
    def display_annotations(self, doc):
        self.doc = doc
        
        # Clear existing
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # Title
        title = QLabel(f"💬 Annotations: {doc['title']}")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setStyleSheet("color: #1a73e8; margin: 15px 0;")
        self.content_layout.addWidget(title)
        
        # Document info
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            background: #e8f4f8;
            padding: 15px;
            border-radius: 12px;
            margin: 15px 0;
        """)
        info_layout = QVBoxLayout()
        info_label = QLabel(f"📄 {doc['description'][:150]}...")
        info_label.setStyleSheet("color: #1a73e8; font-size: 13px;")
        info_label.setWordWrap(True)
        info_layout.addWidget(info_label)
        info_frame.setLayout(info_layout)
        self.content_layout.addWidget(info_frame)
        
        # Add annotation form
        form_frame = QFrame()
        form_frame.setStyleSheet("""
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin: 15px 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        """)
        form_layout = QVBoxLayout()
        
        form_title = QLabel("✏ Add New Annotation")
        form_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        form_title.setStyleSheet("color: #333; margin-bottom: 15px;")
        form_layout.addWidget(form_title)
        
        self.annotation_text = QTextEdit()
        self.annotation_text.setPlaceholderText("Enter your annotation or comment...")
        self.annotation_text.setMaximumHeight(120)
        self.annotation_text.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.annotation_text)
        
        add_btn = QPushButton("💬 Add Annotation")
        add_btn.setMaximumWidth(200)
        add_btn.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1a73e8, stop:1 #4285f4);
            color: white;
            font-size: 14px;
            font-weight: bold;
            border-radius: 8px;
            padding: 10px;
        """)
        add_btn.clicked.connect(self.add_annotation)
        form_layout.addWidget(add_btn)
        
        form_frame.setLayout(form_layout)
        self.content_layout.addWidget(form_frame)
        
        # Load existing annotations
        self.load_annotations()
    
    def load_annotations(self):
        worker = APIWorker(f"/documents/{self.doc_id}/annotations", token=self.token)
        self.workers.append(worker)
        worker.finished.connect(self.display_existing_annotations)
        worker.start()
    
    def display_existing_annotations(self, annotations):
        # Annotations header
        annotations_title = QLabel("📝 Existing Annotations")
        annotations_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        annotations_title.setStyleSheet("color: #333; margin: 20px 0 10px 0;")
        self.content_layout.addWidget(annotations_title)
        
        if annotations:
            for annotation in annotations:
                annotation_card = QFrame()
                annotation_card.setStyleSheet("""
                    background: white;
                    padding: 15px;
                    border-radius: 12px;
                    margin: 8px 0;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    border-left: 4px solid #667eea;
                """)
                annotation_layout = QVBoxLayout()
                
                # Header with department and date
                header_layout = QHBoxLayout()
                dept_label = QLabel(f"🏢 {annotation['department']}")
                dept_label.setStyleSheet("color: #667eea; font-weight: bold; font-size: 13px;")
                header_layout.addWidget(dept_label)
                
                date_label = QLabel(f"📅 {annotation['created_at'][:10]}")
                date_label.setStyleSheet("color: #999; font-size: 12px;")
                header_layout.addWidget(date_label)
                header_layout.addStretch()
                
                annotation_layout.addLayout(header_layout)
                
                # Annotation text
                text_label = QLabel(annotation['text'])
                text_label.setWordWrap(True)
                text_label.setStyleSheet("color: #333; font-size: 14px; margin-top: 8px;")
                annotation_layout.addWidget(text_label)
                
                annotation_card.setLayout(annotation_layout)
                self.content_layout.addWidget(annotation_card)
        else:
            no_annotations = QLabel("💭 No annotations yet. Be the first to add one!")
            no_annotations.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_annotations.setStyleSheet("""
                color: #666;
                padding: 30px;
                background: #f8f9fa;
                border-radius: 12px;
                font-size: 14px;
                border: 2px dashed #ddd;
            """)
            self.content_layout.addWidget(no_annotations)
        
        self.content_layout.addStretch()
    
    def add_annotation(self):
        text = self.annotation_text.toPlainText().strip()
        
        if not text:
            QMessageBox.warning(self, "Validation Error", "Please enter annotation text")
            return
        
        data = {
            "doc_id": self.doc_id,
            "text": text
        }
        
        worker = APIWorker("/documents/annotate", "POST", data, token=self.token)
        self.workers.append(worker)
        worker.finished.connect(self.on_annotation_success)
        worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        worker.start()
    
    def on_annotation_success(self, result):
        QMessageBox.information(self, "Success", "✅ Annotation added successfully!")
        self.annotation_text.clear()
        # Reload annotations
        self.display_annotations(self.doc)
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class ForwardWidget(QWidget):
    """Forward document to other departments"""
    go_back = pyqtSignal()
    forward_success = pyqtSignal()
    
    def __init__(self, doc_id, token, user):
        super().__init__()
        self.doc_id = doc_id
        self.token = token
        self.user = user
        self.doc = None
        self.workers = []  # Store active workers
        self.init_ui()
        self.load_document()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Back button
        back_btn = QPushButton("← Back to Dashboard")
        back_btn.setMaximumWidth(200)
        back_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
            padding: 10px;
        """)
        back_btn.clicked.connect(self.go_back.emit)
        layout.addWidget(back_btn)
        
        # Content
        self.content_layout = QVBoxLayout()
        layout.addLayout(self.content_layout)
        
        self.setLayout(layout)
    
    def load_document(self):
        self.worker = APIWorker(f"/documents/{self.doc_id}", token=self.token)
        self.workers.append(self.worker)  # Track worker
        self.worker.finished.connect(self.display_forward)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        self.worker.start()
    
    def display_forward(self, doc):
        self.doc = doc
        
        # Clear existing
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # Title
        title = QLabel(f"➡ Forward: {doc['title']}")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setStyleSheet("color: #1a73e8; margin: 15px 0;")
        self.content_layout.addWidget(title)
        
        # Current recipients info
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            background: #e8f4f8;
            padding: 20px;
            border-radius: 12px;
            border-left: 4px solid #1a73e8;
            margin: 15px 0;
        """)
        info_layout = QVBoxLayout()
        info_label = QLabel(f"<b>Current Recipients:</b> {', '.join(doc['receiving_departments'])}")
        info_label.setStyleSheet("color: #1a73e8; font-size: 13px;")
        info_layout.addWidget(info_label)
        info_frame.setLayout(info_layout)
        self.content_layout.addWidget(info_frame)
        
        # Check available departments
        departments = ["HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"]
        current_dept = self.user["department"]
        receiving = doc["receiving_departments"]
        available = [d for d in departments if d != current_dept and d not in receiving]
        
        if not available:
            warning = QLabel("⚠ This document has already been forwarded to all departments.")
            warning.setStyleSheet("""
                color: #856404;
                padding: 20px;
                background: #fff3cd;
                border-radius: 12px;
                margin: 20px 0;
                font-size: 13px;
            """)
            self.content_layout.addWidget(warning)
            
            back_btn = QPushButton("← Go Back")
            back_btn.clicked.connect(self.go_back.emit)
            back_btn.setMaximumWidth(150)
            back_btn.setStyleSheet("""
                background: #f1f3f4;
                color: #333;
                border-radius: 8px;
                font-weight: bold;
            """)
            self.content_layout.addWidget(back_btn)
            self.content_layout.addStretch()
            return
        
        # Department selection
        select_label = QLabel("Select departments to forward to:")
        select_label.setStyleSheet("margin: 20px 0 10px 0; font-weight: bold; color: #333; font-size: 14px;")
        self.content_layout.addWidget(select_label)
        
        self.dept_checkboxes = []
        dept_container = QWidget()
        dept_container.setStyleSheet("""
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin: 10px 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        """)
        dept_layout = QVBoxLayout()
        
        for dept in available:
            checkbox = QCheckBox(dept)
            checkbox.setStyleSheet("padding: 10px; font-size: 13px; color: #333;")
            self.dept_checkboxes.append(checkbox)
            dept_layout.addWidget(checkbox)
        
        dept_container.setLayout(dept_layout)
        self.content_layout.addWidget(dept_container)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        
        forward_btn = QPushButton("✉ Forward Document")
        forward_btn.setMinimumHeight(48)
        forward_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #34c759, stop:1 #28a745);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                padding: 10px 20px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #30b350, stop:1 #229237);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2da349, stop:1 #1e7e34);
            }
        """)
        forward_btn.clicked.connect(self.forward_document)
        btn_layout.addWidget(forward_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setMinimumHeight(48)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                color: #333;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                padding: 10px 20px;
                border: none;
            }
            QPushButton:hover {
                background: #e8eaed;
                color: #d93025;
            }
            QPushButton:pressed {
                background: #dadce0;
            }
        """)
        cancel_btn.clicked.connect(self.go_back.emit)
        btn_layout.addWidget(cancel_btn)
        
        self.content_layout.addLayout(btn_layout)
        self.content_layout.addStretch()
    
    def forward_document(self):
        selected_depts = [cb.text() for cb in self.dept_checkboxes if cb.isChecked()]
        
        if not selected_depts:
            QMessageBox.warning(self, "Validation Error", "Please select at least one department to forward to")
            return
        
        data = {
            "doc_id": self.doc_id,
            "to_departments": json.dumps(selected_depts)
        }
        
        self.forward_worker = APIWorker("/documents/forward", "POST", data, token=self.token)
        self.workers.append(self.forward_worker)  # Track worker
        self.forward_worker.finished.connect(lambda r: self.on_forward_success(selected_depts))
        self.forward_worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        self.forward_worker.start()
    
    def on_forward_success(self, depts):
        QMessageBox.information(self, "Success", 
                               f"✅ Document forwarded successfully to:\n{', '.join(depts)}")
        self.forward_success.emit()
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class HistoryWidget(QWidget):
    """View all forwarding history"""
    
    def __init__(self, token):
        super().__init__()
        self.token = token
        self.workers = []  # Store active workers
        self.init_ui()
        self.load_history()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Header
        header_layout = QHBoxLayout()
        header = QLabel("📜 Document History")
        header.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        header.setStyleSheet("color: #1a73e8; margin: 15px;")
        header_layout.addWidget(header, 1)
        
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setMaximumWidth(150)
        refresh_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
        """)
        refresh_btn.clicked.connect(self.load_history)
        header_layout.addWidget(refresh_btn)
        
        layout.addLayout(header_layout)
        
        # Scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background: #f5f6f5;")
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout()
        self.content_widget.setLayout(self.content_layout)
        self.scroll.setWidget(self.content_widget)
        
        layout.addWidget(self.scroll)
        self.setLayout(layout)
    
    def load_history(self):
        # Clear existing
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        loading = QLabel("⏳ Loading history...")
        loading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loading.setStyleSheet("padding: 40px; color: #666; font-size: 14px;")
        self.content_layout.addWidget(loading)
        
        self.worker = APIWorker("/documents/list", token=self.token)
        self.workers.append(self.worker)  # Track worker
        self.worker.finished.connect(self.display_history)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        self.worker.start()
    
    def display_history(self, docs):
        # Clear loading message
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if not docs:
            no_docs = QLabel("📭 No documents found")
            no_docs.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_docs.setStyleSheet("""
                padding: 40px;
                color: #666;
                background: white;
                border-radius: 12px;
                font-size: 14px;
            """)
            self.content_layout.addWidget(no_docs)
            return
        
        for doc in docs:
            self.load_doc_history(doc)
    
    def load_doc_history(self, doc):
        worker = APIWorker(f"/history/{doc['id']}", token=self.token)
        self.workers.append(worker)  # Track worker
        worker.finished.connect(lambda h: self.add_doc_history(doc, h))
        worker.start()
    
    def add_doc_history(self, doc, history):
        if history:
            # Document card
            doc_frame = QFrame()
            doc_frame.setStyleSheet("""
                background: white;
                padding: 20px;
                border-radius: 12px;
                margin: 8px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            """)
            doc_layout = QVBoxLayout()
            
            # Document title
            title = QLabel(f"📄 {doc['title']}")
            title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
            title.setStyleSheet("color: #333; margin-bottom: 12px;")
            doc_layout.addWidget(title)
            
            # History entries
            for h in history:
                entry = QLabel(f"• From <b>{h['from_department']}</b> → <b>{h['to_department']}</b> "
                             f"on {h['timestamp'][:10]}")
                entry.setStyleSheet("color: #444; padding: 8px 0; padding-left: 20px; font-size: 13px;")
                doc_layout.addWidget(entry)
            
            doc_frame.setLayout(doc_layout)
            self.content_layout.addWidget(doc_frame)
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class RoutingRulesWidget(QWidget):
    """Widget for managing conditional document routing rules"""
    
    def __init__(self, user, token):
        super().__init__()
        self.user = user
        self.token = token
        self.workers = []
        self.init_ui()
        self.load_rules()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Header
        header = QLabel("🔀 Document Routing Rules")
        header.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        header.setStyleSheet("color: #1a73e8; margin: 15px;")
        layout.addWidget(header)
        
        # Description
        desc = QLabel("Configure rules to automatically route documents based on content keywords")
        desc.setStyleSheet("color: #666; font-size: 14px; margin-bottom: 20px;")
        layout.addWidget(desc)
        
        # Tabs for rules management
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
            QTabBar::tab {
                background: #f1f3f4;
                padding: 12px 24px;
                border-radius: 8px 8px 0 0;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #1a73e8;
                color: white;
            }
        """)
        
        # Create Rule Tab
        create_rule_widget = self.create_rule_form()
        tabs.addTab(create_rule_widget, "➕ Create Rule")
        
        # Manage Rules Tab
        manage_rules_widget = self.create_manage_rules_widget()
        tabs.addTab(manage_rules_widget, "📋 Manage Rules")
        
        layout.addWidget(tabs)
        self.setLayout(layout)
    
    def create_rule_form(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        form_container = QWidget()
        form_container.setStyleSheet("""
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        """)
        form_layout = QVBoxLayout()
        
        # Keyword field
        keyword_label = QLabel("Trigger Keyword *")
        keyword_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
        form_layout.addWidget(keyword_label)
        
        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("Enter keyword to trigger routing (e.g., 'urgent', 'finance', 'contract')")
        self.keyword_input.setMinimumHeight(48)
        self.keyword_input.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.keyword_input)
        
        # Target department
        target_label = QLabel("Target Department *")
        target_label.setStyleSheet("font-weight: bold; color: #333; margin-top: 15px; margin-bottom: 5px;")
        form_layout.addWidget(target_label)
        
        self.target_dept = QComboBox()
        departments = ["HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"]
        available_depts = [d for d in departments if d != self.user["department"]]
        self.target_dept.addItems(available_depts)
        self.target_dept.setMinimumHeight(48)
        self.target_dept.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.target_dept)
        
        # Description
        desc_label = QLabel("Description (Optional)")
        desc_label.setStyleSheet("font-weight: bold; color: #333; margin-top: 15px; margin-bottom: 5px;")
        form_layout.addWidget(desc_label)
        
        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("Describe when this rule should be applied")
        self.description_input.setMaximumHeight(100)
        self.description_input.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        form_layout.addWidget(self.description_input)
        
        # Create button
        create_btn = QPushButton("✅ Create Routing Rule")
        create_btn.setMinimumHeight(48)
        create_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #27ae60, stop:1 #2ecc71);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                margin-top: 20px;
                padding: 10px 20px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #229954, stop:1 #27ae60);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1e7e34, stop:1 #239b56);
            }
            QPushButton:disabled {
                background: #f1f3f4;
                color: #999;
            }
        """)
        create_btn.clicked.connect(self.create_rule)
        form_layout.addWidget(create_btn)
        
        # Status label
        self.create_status = QLabel("")
        self.create_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.create_status.setStyleSheet("margin-top: 15px; font-size: 13px;")
        form_layout.addWidget(self.create_status)
        
        form_container.setLayout(form_layout)
        layout.addWidget(form_container)
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_manage_rules_widget(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh Rules")
        refresh_btn.setMaximumWidth(150)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                color: #333;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px 15px;
                border: none;
                margin-bottom: 10px;
            }
            QPushButton:hover {
                background: #e8eaed;
                color: #1a73e8;
            }
            QPushButton:pressed {
                background: #dadce0;
            }
        """)
        refresh_btn.clicked.connect(self.load_rules)
        layout.addWidget(refresh_btn)
        
        # Rules list
        self.rules_scroll = QScrollArea()
        self.rules_scroll.setWidgetResizable(True)
        self.rules_scroll.setStyleSheet("border: none; background: #f5f6f5;")
        
        self.rules_content = QWidget()
        self.rules_layout = QVBoxLayout()
        self.rules_content.setLayout(self.rules_layout)
        self.rules_scroll.setWidget(self.rules_content)
        
        layout.addWidget(self.rules_scroll)
        widget.setLayout(layout)
        return widget
    
    def create_rule(self):
        keyword = self.keyword_input.text().strip()
        target_department = self.target_dept.currentText()
        description = self.description_input.toPlainText().strip()
        
        if not keyword:
            QMessageBox.warning(self, "Validation Error", "Please enter a keyword")
            return
        
        data = {
            "keyword": keyword,
            "target_department": target_department,
            "description": description if description else None
        }
        
        worker = APIWorker("/rules/create", "POST", data, token=self.token)
        self.workers.append(worker)
        worker.finished.connect(self.on_create_success)
        worker.error.connect(self.on_create_error)
        worker.start()
    
    def on_create_success(self, result):
        self.create_status.setText("✅ Routing rule created successfully!")
        self.create_status.setStyleSheet("color: #27ae60; font-weight: bold; font-size: 13px;")
        
        # Clear form
        self.keyword_input.clear()
        self.description_input.clear()
        self.target_dept.setCurrentIndex(0)
        
        # Refresh rules list
        self.load_rules()
        QMessageBox.information(self, "Success", "✅ Routing rule created successfully!")
    
    def on_create_error(self, error):
        self.create_status.setText(f"❌ Error: {error}")
        self.create_status.setStyleSheet("color: #e74c3c; font-weight: bold; font-size: 13px;")
    
    def load_rules(self):
        # Clear existing rules
        for i in reversed(range(self.rules_layout.count())):
            widget = self.rules_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        # Add loading message
        loading = QLabel("⏳ Loading routing rules...")
        loading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loading.setStyleSheet("padding: 40px; color: #666; font-size: 14px;")
        self.rules_layout.addWidget(loading)
        
        worker = APIWorker("/rules/list", token=self.token)
        self.workers.append(worker)
        worker.finished.connect(self.display_rules)
        worker.error.connect(lambda e: QMessageBox.warning(self, "Error", f"Failed to load rules: {e}"))
        worker.start()
    
    def display_rules(self, rules):
        # Clear loading message
        for i in reversed(range(self.rules_layout.count())):
            widget = self.rules_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if rules:
            for rule in rules:
                rule_card = QFrame()
                rule_card.setStyleSheet("""
                    background: white;
                    padding: 20px;
                    border-radius: 12px;
                    margin: 8px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                """)
                rule_layout = QHBoxLayout()
                
                # Rule info
                info_layout = QVBoxLayout()
                
                keyword_label = QLabel(f"🔑 Keyword: {rule['keyword']}")
                keyword_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
                keyword_label.setStyleSheet("color: #333; margin-bottom: 5px;")
                info_layout.addWidget(keyword_label)
                
                target_label = QLabel(f"🎯 Routes to: {rule['target_department']}")
                target_label.setStyleSheet("color: #1a73e8; font-size: 13px; margin-bottom: 5px;")
                info_layout.addWidget(target_label)
                
                if rule.get('description'):
                    desc_label = QLabel(f"📝 {rule['description']}")
                    desc_label.setStyleSheet("color: #666; font-size: 12px;")
                    desc_label.setWordWrap(True)
                    info_layout.addWidget(desc_label)
                
                # Status
                status_text = "🟢 Active" if rule.get('active', True) else "🔴 Inactive"
                status_label = QLabel(status_text)
                status_label.setStyleSheet("color: #27ae60 if rule.get('active', True) else #e74c3c; font-size: 12px;")
                info_layout.addWidget(status_label)
                
                created_label = QLabel(f"📅 Created: {rule['created_at'][:10]}")
                created_label.setStyleSheet("color: #999; font-size: 11px;")
                info_layout.addWidget(created_label)
                
                rule_layout.addLayout(info_layout, 4)
                
                # Actions
                actions_layout = QVBoxLayout()
                
                delete_btn = QPushButton("🗑 Delete")
                delete_btn.setMaximumWidth(100)
                delete_btn.setStyleSheet("""
                    QPushButton {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e74c3c, stop:1 #c0392b);
                        color: white;
                        border-radius: 8px;
                        font-weight: bold;
                        padding: 8px 12px;
                        border: none;
                    }
                    QPushButton:hover {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #dc3545, stop:1 #b52d3c);
                    }
                    QPushButton:pressed {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #c82333, stop:1 #a71e2a);
                    }
                """)
                delete_btn.clicked.connect(lambda checked, r=rule: self.delete_rule(r))
                actions_layout.addWidget(delete_btn)
                
                actions_layout.addStretch()
                rule_layout.addLayout(actions_layout, 1)
                
                rule_card.setLayout(rule_layout)
                self.rules_layout.addWidget(rule_card)
            
            self.rules_layout.addStretch()
        else:
            no_rules = QLabel("📋 No routing rules configured yet")
            no_rules.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_rules.setStyleSheet("""
                padding: 40px;
                color: #666;
                background: white;
                border-radius: 12px;
                font-size: 14px;
                border: 2px dashed #ddd;
            """)
            self.rules_layout.addWidget(no_rules)
    
    def delete_rule(self, rule):
        reply = QMessageBox.question(
            self, 
            "Confirm Delete", 
            f"Are you sure you want to delete the routing rule for keyword '{rule['keyword']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            worker = APIWorker(f"/rules/{rule['id']}", "DELETE", token=self.token)
            self.workers.append(worker)
            worker.finished.connect(lambda r: self.on_delete_success(rule['keyword']))
            worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
            worker.start()
    
    def on_delete_success(self, keyword):
        QMessageBox.information(self, "Success", f"✅ Routing rule for '{keyword}' deleted successfully")
        self.load_rules()
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class AdminPanel(QWidget):
    """Admin panel for user management"""
    
    def __init__(self, token):
        super().__init__()
        self.token = token
        self.workers = []  # Store active workers
        self.init_ui()
        self.load_users()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Header
        header = QLabel("⚙ Admin Panel")
        header.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        header.setStyleSheet("color: #1a73e8; margin: 15px;")
        layout.addWidget(header)
        
        # Tabs
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
            QTabBar::tab {
                background: #f1f3f4;
                padding: 12px 24px;
                border-radius: 8px 8px 0 0;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #1a73e8;
                color: white;
            }
        """)
        
        # User Management Tab
        user_mgmt_widget = QWidget()
        user_mgmt_layout = QVBoxLayout()
        
        refresh_btn = QPushButton("🔄 Refresh Users")
        refresh_btn.setMaximumWidth(150)
        refresh_btn.setStyleSheet("""
            background: #f1f3f4;
            color: #333;
            border-radius: 8px;
            font-weight: bold;
        """)
        refresh_btn.clicked.connect(self.load_users)
        user_mgmt_layout.addWidget(refresh_btn)
        
        self.users_scroll = QScrollArea()
        self.users_scroll.setWidgetResizable(True)
        self.users_scroll.setStyleSheet("border: none; background: #f5f6f5;")
        
        self.users_content = QWidget()
        self.users_layout = QVBoxLayout()
        self.users_content.setLayout(self.users_layout)
        self.users_scroll.setWidget(self.users_content)
        
        user_mgmt_layout.addWidget(self.users_scroll)
        user_mgmt_widget.setLayout(user_mgmt_layout)
        
        tabs.addTab(user_mgmt_widget, "👥 User Management")
        
        # Create User Tab
        create_user_widget = self.create_user_form()
        tabs.addTab(create_user_widget, "➕ Create New User")
        
        # Storage Statistics Tab
        storage_stats_widget = self.create_storage_stats_widget()
        tabs.addTab(storage_stats_widget, "💾 Storage Stats")
        
        layout.addWidget(tabs)
        self.setLayout(layout)
    
    def create_user_form(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        form_title = QLabel("➕ Create New User")
        form_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        form_title.setStyleSheet("margin: 15px 0; color: #333;")
        layout.addWidget(form_title)
        
        # Form fields
        layout.addWidget(QLabel("Full Name *").setStyleSheet("font-weight: bold; color: #333;"))
        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText("Enter full name")
        self.new_name.setMinimumHeight(48)
        self.new_name.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        layout.addWidget(self.new_name)
        
        layout.addWidget(QLabel("Email Address *").setStyleSheet("font-weight: bold; color: #333; margin-top: 15px;"))
        self.new_email = QLineEdit()
        self.new_email.setPlaceholderText("user@kmrl.in")
        self.new_email.setMinimumHeight(48)
        self.new_email.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        layout.addWidget(self.new_email)
        
        layout.addWidget(QLabel("Password *").setStyleSheet("font-weight: bold; color: #333; margin-top: 15px;"))
        self.new_password = QLineEdit()
        self.new_password.setPlaceholderText("Enter password")
        self.new_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_password.setMinimumHeight(48)
        self.new_password.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        layout.addWidget(self.new_password)
        
        layout.addWidget(QLabel("Department *").setStyleSheet("font-weight: bold; color: #333; margin-top: 15px;"))
        self.new_department = QComboBox()
        self.new_department.addItems(["HR", "Engineering", "Procurement", "Finance", 
                                      "Legal", "Operations", "Administration"])
        self.new_department.setMinimumHeight(48)
        self.new_department.setStyleSheet("""
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            font-size: 14px;
        """)
        layout.addWidget(self.new_department)
        
        create_btn = QPushButton("✅ Create User")
        create_btn.setMinimumHeight(48)
        create_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1a73e8, stop:1 #4285f4);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                margin-top: 20px;
                padding: 10px 20px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1557b0, stop:1 #3367d6);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1245a3, stop:1 #2b5ce6);
            }
            QPushButton:disabled {
                background: #f1f3f4;
                color: #999;
            }
        """)
        create_btn.clicked.connect(self.create_user)
        layout.addWidget(create_btn)
        
        self.create_status = QLabel("")
        self.create_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.create_status.setStyleSheet("margin-top: 15px; font-size: 13px;")
        layout.addWidget(self.create_status)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def load_users(self):
        self.worker = APIWorker("/admin/users", token=self.token)
        self.workers.append(self.worker)  # Track worker
        self.worker.finished.connect(self.display_users)
        self.worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
        self.worker.start()
    
    def display_users(self, users):
        # Clear existing
        for i in reversed(range(self.users_layout.count())):
            widget = self.users_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        if users:
            for user in users:
                user_card = QFrame()
                user_card.setStyleSheet("""
                    background: white;
                    padding: 20px;
                    border-radius: 12px;
                    margin: 8px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                """)
                user_layout = QHBoxLayout()
                
                # User info
                info_layout = QVBoxLayout()
                name_label = QLabel(f"<b>{user['name']}</b>")
                name_label.setFont(QFont("Segoe UI", 13))
                name_label.setStyleSheet("color: #333;")
                info_layout.addWidget(name_label)
                
                email_label = QLabel(user['email'])
                email_label.setStyleSheet("color: #666; font-size: 12px;")
                info_layout.addWidget(email_label)
                
                user_layout.addLayout(info_layout, 2)
                
                # Department and role
                dept_layout = QVBoxLayout()
                dept_label = QLabel(f"Department: {user['department']}")
                dept_label.setStyleSheet("font-size: 13px; color: #333;")
                dept_layout.addWidget(dept_label)
                
                role_label = QLabel(f"Role: {user['role']}")
                role_label.setStyleSheet("color: #1a73e8; font-size: 12px;")
                dept_layout.addWidget(role_label)
                
                user_layout.addLayout(dept_layout, 2)
                
                # Delete button
                if user['role'] != 'admin':
                    delete_btn = QPushButton("🗑 Delete")
                    delete_btn.setMaximumWidth(120)
                    delete_btn.setStyleSheet("""
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #d32f2f, stop:1 #f44336);
                        color: white;
                        border-radius: 8px;
                        font-weight: bold;
                    """)
                    delete_btn.clicked.connect(lambda checked, u=user: self.delete_user(u))
                    user_layout.addWidget(delete_btn)
                
                user_card.setLayout(user_layout)
                self.users_layout.addWidget(user_card)
            
            self.users_layout.addStretch()
        else:
            no_users = QLabel("No users found")
            no_users.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_users.setStyleSheet("""
                padding: 40px;
                color: #666;
                background: white;
                border-radius: 12px;
                font-size: 14px;
            """)
            self.users_layout.addWidget(no_users)
    
    def delete_user(self, user):
        reply = QMessageBox.question(self, "Confirm Delete", 
                                     f"Are you sure you want to delete user '{user['name']}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            worker = APIWorker(f"/admin/users/{user['id']}", "DELETE", token=self.token)
            self.workers.append(worker)  # Track worker
            worker.finished.connect(lambda r: self.on_delete_success(user['name']))
            worker.error.connect(lambda e: QMessageBox.warning(self, "Error", str(e)))
            worker.start()
    
    def on_delete_success(self, name):
        QMessageBox.information(self, "Success", f"✅ User '{name}' deleted successfully")
        self.load_users()
    
    def create_user(self):
        name = self.new_name.text().strip()
        email = self.new_email.text().strip()
        password = self.new_password.text()
        department = self.new_department.currentText()
        
        if not all([name, email, password, department]):
            QMessageBox.warning(self, "Validation Error", "Please fill all required fields")
            return
        
        data = {
            "name": name,
            "email": email,
            "password": password,
            "department": department
        }
        
        worker = APIWorker("/auth/register", "POST", data, token=self.token)
        self.workers.append(worker)  # Track worker
        worker.finished.connect(self.on_create_success)
        worker.error.connect(lambda e: self.on_create_error(e))
        worker.start()
    
    def on_create_success(self, result):
        self.create_status.setText("✅ User created successfully!")
        self.create_status.setStyleSheet("color: #34c759; font-weight: bold; font-size: 13px;")
        
        # Clear form
        self.new_name.clear()
        self.new_email.clear()
        self.new_password.clear()
        self.new_department.setCurrentIndex(0)
        
        QMessageBox.information(self, "Success", "✅ User created successfully!")
        self.load_users()
    
    def on_create_error(self, error):
        self.create_status.setText(f"❌ Error: {error}")
        self.create_status.setStyleSheet("color: #d32f2f; font-weight: bold; font-size: 13px;")
    
    def create_storage_stats_widget(self):
        """Create storage statistics widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Header
        header = QLabel("💾 Storage Efficiency Statistics")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("margin: 15px 0; color: #333;")
        layout.addWidget(header)
        
        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh Statistics")
        refresh_btn.setMaximumWidth(200)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border-radius: 8px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background: #1557b0;
            }
        """)
        refresh_btn.clicked.connect(self.load_storage_stats)
        layout.addWidget(refresh_btn)
        
        # Stats display area
        self.stats_frame = QFrame()
        self.stats_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 12px;
                padding: 20px;
                margin: 15px 0;
                border: 1px solid #e0e0e0;
            }
        """)
        self.stats_layout = QVBoxLayout()
        self.stats_frame.setLayout(self.stats_layout)
        
        layout.addWidget(self.stats_frame)
        layout.addStretch()
        
        widget.setLayout(layout)
        
        # Load initial stats
        self.load_storage_stats()
        
        return widget
    
    def load_storage_stats(self):
        """Load storage statistics from backend"""
        try:
            worker = APIWorker("/documents/storage-stats", token=self.token)
            self.workers.append(worker)
            worker.finished.connect(self.display_storage_stats)
            worker.error.connect(lambda e: print(f"Error loading storage stats: {e}"))
            worker.start()
        except Exception as e:
            print(f"Error loading storage stats: {e}")
    
    def display_storage_stats(self, stats):
        """Display storage statistics"""
        # Clear existing stats
        for i in reversed(range(self.stats_layout.count())):
            child = self.stats_layout.itemAt(i).widget()
            if child:
                child.deleteLater()
        
        # Create stats cards
        stats_grid = QHBoxLayout()
        stats_grid.setSpacing(15)
        
        # Total Documents Card
        total_card = self.create_stat_card(
            "📄", "Total Documents", 
            str(stats.get('total_documents', 0)),
            "#2196F3"
        )
        stats_grid.addWidget(total_card)
        
        # Unique Files Card
        unique_card = self.create_stat_card(
            "🔑", "Unique Files", 
            str(stats.get('unique_files', 0)),
            "#4CAF50"
        )
        stats_grid.addWidget(unique_card)
        
        # Duplicate Groups Card
        dup_card = self.create_stat_card(
            "🔄", "Duplicate Groups", 
            str(stats.get('duplicate_groups', 0)),
            "#FF9800"
        )
        stats_grid.addWidget(dup_card)
        
        # Efficiency Card
        eff_card = self.create_stat_card(
            "⚡", "Storage Efficiency", 
            str(stats.get('efficiency_percentage', '0%')),
            "#9C27B0"
        )
        stats_grid.addWidget(eff_card)
        
        self.stats_layout.addLayout(stats_grid)
        
        # Storage Saved Info
        storage_info = QLabel(f"💾 Estimated Storage Saved: {stats.get('storage_saved_estimate', '0 MB')}")
        storage_info.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        storage_info.setStyleSheet("color: #2e7d32; margin: 15px 0; text-align: center;")
        storage_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stats_layout.addWidget(storage_info)
        
        # Explanation
        explanation = QLabel(
            "📊 Storage efficiency is calculated based on duplicate file detection.\n"
            "When duplicate files are uploaded, the system reuses existing files,\n"
            "saving disk space and improving performance."
        )
        explanation.setStyleSheet("color: #666; font-size: 12px; margin: 10px 0;")
        explanation.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stats_layout.addWidget(explanation)
    
    def create_stat_card(self, icon, title, value, color):
        """Create a statistics card widget"""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border-left: 5px solid {color};
                border-radius: 8px;
                padding: 15px;
                margin: 5px;
            }}
        """)
        
        layout = QVBoxLayout()
        
        # Icon and title
        header = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 24px;")
        header.addWidget(icon_label)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title_label.setStyleSheet(f"color: {color};")
        header.addWidget(title_label)
        header.addStretch()
        
        layout.addLayout(header)
        
        # Value
        value_label = QLabel(value)
        value_label.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        value_label.setStyleSheet("color: #333; margin: 5px 0;")
        layout.addWidget(value_label)
        
        card.setLayout(layout)
        return card
    
    def __del__(self):
        for worker in self.workers:
            worker.quit()
            worker.wait()
        self.workers.clear()

class MainWindow(QMainWindow):
    """Enhanced main application window"""
    
    def __init__(self):
        super().__init__()
        self.user = None
        self.token = None
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("KMRL Document Management System")
        self.setGeometry(100, 100, 1400, 800)
        self.setMinimumSize(1200, 700)
        
        # Center window on screen
        screen = QGuiApplication.primaryScreen()
        screen_geometry = screen.availableGeometry()
        self.move((screen_geometry.width() - self.width()) // 2, 
                 (screen_geometry.height() - self.height()) // 2)
        
        # Apply modern stylesheet
        self.setStyleSheet("""
            QMainWindow {
                background: #f8f9fa;
            }
            QPushButton {
                border: none;
                border-radius: 8px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 13px;
                transition: all 0.3s ease;
            }
            QPushButton:hover {
                transform: scale(1.02);
            }
            QPushButton:pressed {
                transform: scale(0.98);
            }
            QLineEdit, QTextEdit, QComboBox {
                padding: 12px;
                border: 2px solid #e9ecef;
                border-radius: 8px;
                background: white;
                color: #212529;                 /* <-- ensure contrast text color */
                font-size: 14px;
                selection-background-color: #667eea;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
                border-color: #667eea;
                background: #f8f9ff;
                color: #212529;                 /* <-- keep focused color readable */
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
            QTabWidget::pane {
                border: 1px solid #e9ecef;
                border-radius: 12px;
                background: white;
            }
            QTabBar::tab {
                background: #f8f9fa;
                padding: 12px 24px;
                border-radius: 8px 8px 0 0;
                margin-right: 4px;
                color: #6c757d;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: white;
                color: #667eea;
                border-bottom: 2px solid #667eea;
            }
            QTabBar::tab:hover {
                background: #e9ecef;
            }
        """)
        
        # Stack widget for different screens
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        
        # Login screen
        self.login_widget = LoginWidget()
        self.login_widget.login_success.connect(self.on_login_success)
        self.stack.addWidget(self.login_widget)
        
        self.show()
    
    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setMinimumWidth(260)
        sidebar.setMaximumWidth(260)
        sidebar.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2c3e50, stop:1 #34495e);
                border: none;
            }
            QPushButton {
                text-align: left;
                padding: 15px 25px;
                border-radius: 0;
                font-size: 14px;
                font-weight: bold;
                color: #ecf0f1;
                background: transparent;
                border: none;
                transition: all 0.3s;
            }
            QPushButton:hover {
                background: rgba(255,255,255,0.1);
                color: white;
                padding-left: 30px;
            }
            QPushButton:pressed {
                background: rgba(255,255,255,0.2);
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # User info header
        user_widget = QWidget()
        user_widget.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3498db, stop:1 #2980b9);
            padding: 20px 20px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        """)
        user_layout = QVBoxLayout()
        
        avatar = QLabel("👨🏻‍💼") #👤
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet("font-size: 40px; margin-bottom: 10px;")
        user_layout.addWidget(avatar)
        
        user_name = QLabel(self.user['name'])
        user_name.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        user_name.setStyleSheet("color: white; text-align: center;")
        user_name.setWordWrap(True)
        user_layout.addWidget(user_name)
        
        dept = QLabel(f"🏛️ {self.user['department']}")
        dept.setStyleSheet("color: rgba(255,255,255,0.8); text-align: center; font-size: 12px;")
        user_layout.addWidget(dept)
        
        role = QLabel(f"🎯 {self.user['role'].title()}")
        role.setStyleSheet("color: rgba(255,255,255,0.8); text-align: center; font-size: 12px;")
        user_layout.addWidget(role)
        
        user_widget.setLayout(user_layout)
        layout.addWidget(user_widget)
        
        # Navigation section
        nav_container = QWidget()
        nav_layout = QVBoxLayout()
        nav_layout.setSpacing(0)
        nav_layout.setContentsMargins(0, 20, 0, 20)
        
        # Navigation buttons
        nav_buttons = [
            ("📊 Dashboard", 0),
            ("📤 Upload Document", 1),
            ("🚇 Routing Rules", 2),
            ("📜 History", 3),
            ("📋 All Documents", 4),
            ("🗄️ Archive", 5)
        ]
        
        if self.user['role'] == 'admin':
            nav_buttons.append(("⚙ Admin Panel", 6))
        
        for text, index in nav_buttons:
            btn = ModernButton(text)
            btn.clicked.connect(lambda checked, idx=index: self.switch_page(idx))
            nav_layout.addWidget(btn)
        
        nav_container.setLayout(nav_layout)
        layout.addWidget(nav_container, 1)
        
        # Logout button at bottom
        logout_container = QWidget()
        logout_container.setFixedHeight(80)
        logout_container.setStyleSheet("border-top: 1px solid rgba(255,255,255,0.1);")
        logout_layout = QVBoxLayout()
        logout_layout.setContentsMargins(15, 10, 15, 10)
        
        logout_btn = ModernButton("🚪 Sign Out")
        logout_btn.setMinimumHeight(50)
        logout_btn.setStyleSheet("""
            QPushButton {
                background: #e74c3c;
                color: white;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #c0392b;
            }
        """)
        logout_btn.clicked.connect(self.logout)
        logout_layout.addWidget(logout_btn)
        
        logout_container.setLayout(logout_layout)
        layout.addWidget(logout_container)
        
        sidebar.setLayout(layout)
        return sidebar

    def on_login_success(self, user, token):
        self.user = user
        self.token = token
        
        # Create main app interface
        main_widget = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Sidebar
        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar)
        
        # Content area
        self.content_stack = QStackedWidget()
        self.content_stack.setStyleSheet("background: #f8f9fa;")
        
        # Dashboard
        self.dashboard = DashboardWidget(user, token)
        self.dashboard.view_document.connect(self.show_document)
        self.dashboard.forward_document.connect(self.show_forward)
        self.dashboard.annotate_document.connect(self.show_annotation)
        self.dashboard.view_file.connect(self.show_file_viewer)
        self.content_stack.addWidget(self.dashboard)
        
        # Upload
        self.upload = UploadWidget(user, token)
        self.upload.upload_success.connect(self.on_upload_success)
        self.content_stack.addWidget(self.upload)
        
        # Routing Rules
        self.routing_rules = RoutingRulesWidget(user, token)
        self.content_stack.addWidget(self.routing_rules)
        
        # History
        self.history = HistoryWidget(token)
        self.content_stack.addWidget(self.history)
        
        # All Documents
        self.all_documents = AllDocumentsWidget(user, token)
        self.all_documents.view_document.connect(self.show_document)
        self.all_documents.forward_document.connect(self.show_forward)
        self.all_documents.annotate_document.connect(self.show_annotation)
        self.all_documents.view_file.connect(self.show_file_viewer)
        self.content_stack.addWidget(self.all_documents)
        
        # Archive
        self.archive = ArchiveWidget(user, token)
        self.archive.view_document.connect(self.show_document)
        self.archive.forward_document.connect(self.show_forward)
        self.archive.annotate_document.connect(self.show_annotation)
        self.archive.view_file.connect(self.show_file_viewer)
        self.content_stack.addWidget(self.archive)
        
        # Admin Panel (if admin)
        if user['role'] == 'admin':
            self.admin = AdminPanel(token)
            self.content_stack.addWidget(self.admin)
        
        main_layout.addWidget(self.content_stack, 1)
        
        main_widget.setLayout(main_layout)
        self.stack.addWidget(main_widget)
        self.stack.setCurrentWidget(main_widget)
    
    def switch_page(self, index):
        self.content_stack.setCurrentIndex(index)
        
        # Refresh data when switching to certain pages
        if index == 0:  # Dashboard
            self.dashboard.refresh()
        elif index == 2:  # Routing Rules
            self.routing_rules.load_rules()
        elif index == 3:  # History
            self.history.load_history()
        elif index == 4:  # All Documents
            self.all_documents.refresh()
        elif index == 5:  # Archive
            self.archive.refresh()
        elif index == 6 and self.user['role'] == 'admin':  # Admin
            self.admin.load_users()
    
    def show_document(self, doc_id):
        view_widget = ViewDocumentWidget(doc_id, self.token)
        view_widget.go_back.connect(self.go_to_dashboard)
        view_widget.show_annotation.connect(self.show_annotation)
        
        # Add to stack
        self.content_stack.addWidget(view_widget)
        self.content_stack.setCurrentWidget(view_widget)
    
    def show_annotation(self, doc_id):
        annotation_widget = AnnotationWidget(doc_id, self.token, self.user)
        annotation_widget.go_back.connect(self.go_to_dashboard)
        
        # Add to stack
        self.content_stack.addWidget(annotation_widget)
        self.content_stack.setCurrentWidget(annotation_widget)
    
    def show_file_viewer(self, doc_id):
        viewer_widget = DocumentViewerWidget(doc_id, self.token)
        viewer_widget.go_back.connect(self.go_to_dashboard)
        
        # Add to stack
        self.content_stack.addWidget(viewer_widget)
        self.content_stack.setCurrentWidget(viewer_widget)
    
    def show_forward(self, doc_id):
        forward_widget = ForwardWidget(doc_id, self.token, self.user)
        forward_widget.go_back.connect(self.go_to_dashboard)
        forward_widget.forward_success.connect(self.go_to_dashboard)
        
        # Add to stack
        self.content_stack.addWidget(forward_widget)
        self.content_stack.setCurrentWidget(forward_widget)
    
    def go_to_dashboard(self):
        # Remove temporary widgets
        while self.content_stack.count() > (7 if self.user['role'] == 'admin' else 6):
            widget = self.content_stack.widget(self.content_stack.count() - 1)
            self.content_stack.removeWidget(widget)
            widget.deleteLater()  # Ensure proper cleanup
        
        self.dashboard.refresh()
        self.content_stack.setCurrentIndex(0)
    
    def on_upload_success(self):
        self.dashboard.refresh()
        self.content_stack.setCurrentIndex(0)
    
    def logout(self):
        # reply = QMessageBox.question(self, 
        #                              "Confirm Sign Out", 
        #                              "Are you sure you want to sign out?",
        #                              buttons = QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        # if reply == QMessageBox.StandardButton.Yes:
            # Clear user data
        self.user = None
        self.token = None
        
        # Clear all widgets except login
        while self.stack.count() > 1:
            widget = self.stack.widget(1)
            self.stack.removeWidget(widget)
            widget.deleteLater()  # Ensure proper cleanup
        
        # Show login screen
        self.stack.setCurrentIndex(0)
        
        # Show logout confirmation
        QMessageBox.information(self, "Signed Out", "You have been successfully signed out.")

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Set application-wide font
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    # Set modern color palette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(248, 249, 250))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(33, 37, 41))
    palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(248, 249, 250))
    palette.setColor(QPalette.ColorRole.Button, QColor(102, 126, 234))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(102, 126, 234))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)
    
    # Set global styles for better contrast
    app.setStyleSheet("""
        QLineEdit, QTextEdit, QComboBox {
            color: #212529;
            background-color: white;
        }
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
            border-color: #667eea;
            background-color: #f8f9ff;
        }
        QLineEdit::placeholder, QTextEdit::placeholder {
            color: #6c757d;
        }
        
        /* Fix QMessageBox and dialog buttons */
        QMessageBox {
            background-color: white;
            color: #212529;
        }
        QMessageBox QPushButton {
            background-color: #1a73e8;
            color: white;
            border: none;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: bold;
            font-size: 12px;
            min-width: 80px;
            min-height: 30px;
        }
        QMessageBox QPushButton:hover {
            background-color: #1557b0;
        }
        QMessageBox QPushButton:pressed {
            background-color: #1245a3;
        }
        QMessageBox QPushButton:default {
            background-color: #34a853;
        }
        QMessageBox QPushButton:default:hover {
            background-color: #2d8f3f;
        }
        
        /* Fix QDialog buttons */
        QDialog QPushButton {
            background-color: #1a73e8;
            color: white;
            border: none;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: bold;
            font-size: 12px;
            min-width: 80px;
            min-height: 30px;
        }
        QDialog QPushButton:hover {
            background-color: #1557b0;
        }
        QDialog QPushButton:pressed {
            background-color: #1245a3;
        }
        
        /* Fix QDialogButtonBox buttons */
        QDialogButtonBox QPushButton {
            background-color: #1a73e8;
            color: white;
            border: none;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: bold;
            font-size: 12px;
            min-width: 80px;
            min-height: 30px;
            margin: 2px;
        }
        QDialogButtonBox QPushButton:hover {
            background-color: #1557b0;
        }
        QDialogButtonBox QPushButton:pressed {
            background-color: #1245a3;
        }
    """)
    
    window = MainWindow()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
