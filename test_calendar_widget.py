#!/usr/bin/env python3
"""
Quick test to demonstrate the calendar date picker feature
Run this to see the calendar widget in action
"""

import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QDateEdit, QLabel, QPushButton
from PyQt6.QtCore import QDate

class CalendarDemo(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calendar Date Picker Demo - KMRL DocFlow")
        self.setGeometry(100, 100, 500, 400)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("📅 Calendar Date Picker Demo")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #1a73e8; margin: 20px;")
        layout.addWidget(title)
        
        # Description
        desc = QLabel("Click on the date fields below to see the calendar popup!")
        desc.setStyleSheet("font-size: 14px; color: #666; margin: 10px;")
        layout.addWidget(desc)
        
        # From Date
        from_label = QLabel("From Date:")
        from_label.setStyleSheet("font-weight: bold; margin-top: 20px;")
        layout.addWidget(from_label)
        
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("dd-MM-yyyy")
        self.from_date.setDate(QDate.currentDate().addMonths(-2))
        self.from_date.setMinimumHeight(40)
        self.from_date.setStyleSheet("""
            QDateEdit {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
                background: white;
            }
            QDateEdit:focus {
                border-color: #667eea;
                background: #f8f9ff;
            }
        """)
        layout.addWidget(self.from_date)
        
        # To Date
        to_label = QLabel("To Date:")
        to_label.setStyleSheet("font-weight: bold; margin-top: 20px;")
        layout.addWidget(to_label)
        
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("dd-MM-yyyy")
        self.to_date.setDate(QDate.currentDate())
        self.to_date.setMinimumHeight(40)
        self.to_date.setStyleSheet("""
            QDateEdit {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
                background: white;
            }
            QDateEdit:focus {
                border-color: #667eea;
                background: #f8f9ff;
            }
        """)
        layout.addWidget(self.to_date)
        
        # Result label
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("margin-top: 20px; padding: 15px; background: #f8f9fa; border-radius: 8px;")
        layout.addWidget(self.result_label)
        
        # Show dates button
        show_btn = QPushButton("Show Selected Date Range")
        show_btn.setMinimumHeight(40)
        show_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1a73e8, stop:1 #4285f4);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                margin-top: 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1557b0, stop:1 #3367d6);
            }
        """)
        show_btn.clicked.connect(self.show_dates)
        layout.addWidget(show_btn)
        
        # Reset button
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.setMinimumHeight(40)
        reset_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                color: #333;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background: #e8eaed;
            }
        """)
        reset_btn.clicked.connect(self.reset_dates)
        layout.addWidget(reset_btn)
        
        layout.addStretch()
        central_widget.setLayout(layout)
        
        # Show initial dates
        self.show_dates()
    
    def show_dates(self):
        from_date = self.from_date.date().toString("dd-MM-yyyy")
        to_date = self.to_date.date().toString("yyyy-MM-dd")
        
        self.result_label.setText(
            f"📅 Selected Date Range:\n\n"
            f"From: {from_date}\n"
            f"To: {to_date}\n\n"
            f"(Backend receives: {self.from_date.date().toString('yyyy-MM-dd')} to {self.to_date.date().toString('yyyy-MM-dd')})"
        )
    
    def reset_dates(self):
        self.from_date.setDate(QDate.currentDate().addMonths(-2))
        self.to_date.setDate(QDate.currentDate())
        self.show_dates()

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    demo = CalendarDemo()
    demo.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()