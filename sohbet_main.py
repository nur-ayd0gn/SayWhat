import socket
import socket
import threading
import json
from PyQt5.QtWidgets import *
from PyQt5.QtCore import QObject, pyqtSignal, QDate, Qt
from PyQt5.QtGui import *
from sohbet import Ui_MainWindow
from datetime import datetime
from deep_translator import GoogleTranslator
from langdetect import detect
import re
import os

class ChatClient(QObject):
    message_received = pyqtSignal(str)
    user_list_received = pyqtSignal(list)


    def __init__(self, host='127.0.0.1', port=12345):
        super().__init__()
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.connect((self.host, self.port))
        self.receive_thread = threading.Thread(target=self.receive_messages)
        self.receive_thread.daemon = True
        self.receive_thread.start()


    def send_username(self, username):
        try:
            self.socket.send(username.encode('utf-8'))
            print(username)
        except Exception as e:
            print(f"Error sending username: {e}")
            

    def receive_messages(self):
        while True:
            try:
                message = self.socket.recv(1024).decode('utf-8')
                if message:
                    try:
                        data = json.loads(message)
                        if data.get("type") == "user_list":
                            self.user_list_received.emit(data["users"])
                        else:
                            self.message_received.emit(message)
                    except json.JSONDecodeError:
                        self.message_received.emit(message)
            except Exception as e:
                print(f"Error receiving message: {e}")
                break

    def send_message(self, message):
        try:
            self.socket.send(message.encode('utf-8'))
        except Exception as e:
            print(f"Error sending message: {e}")

class sohbetmain(QMainWindow):
    def apply_global_stylesheet(self):
        self.setStyleSheet("")

    def __init__(self) -> None:
        super().__init__()
        self.sohbet = Ui_MainWindow()
        self.sohbet.setupUi(self)
        self.chat_client = ChatClient()
        self.chat_client.message_received.connect(self.display_message)
        self.chat_client.user_list_received.connect(self.update_user_list)
        self.sohbet.pushButton_gonder.clicked.connect(self.send_message)
        self.username = ""
        self.sohbet.groupBox_anasohbet.hide()
        self.sohbet.groupBox_gonderilen.hide()
        self.sohbet.groupBox_alinan.hide()
        self.sohbet.dateEdit_tarih.setDate(QDate.currentDate())
        self.sohbet.listWidget_kullanicilar.itemClicked.connect(self.show_chat)
        diller = ["İngilizce", "Fransızca", "Almanca", "İspanyolca", "İtalyanca", "Portekizce", "Rusça", "Japonca", "Korece", "Çince", "Türkçe"]
        self.sohbet.comboBox_gonderceviri.addItems(diller)
        self.sohbet.comboBox_dil.clear()
        self.sohbet.comboBox_dil.addItems(diller)
        self.sohbet.pushButton_sec.clicked.connect(self.translate_received_message_groupbox_alinan)
        
        # Mesaj kutuları için scroll area
        self.scroll_area = QScrollArea(self.sohbet.groupBox_anasohbet)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setGeometry(10, 50, 540, 500)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # Mesaj kutularını içerecek widget
        self.scroll_content = QWidget()
        self.scroll_area.setWidget(self.scroll_content)
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setAlignment(Qt.AlignTop)
        self.scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_layout.setSpacing(15)
        
        self.last_sent_y = 0
        self.last_received_y = 0

        # Kullanıcı adı ve sohbet geçmişi için değişkenler
        self.chat_history = {}
        
        # Mesaj gönderme butonunun bağlanması
        self.sohbet.pushButton_gonder.clicked.connect(self.mesajGonder)
        
        # Enter tuşu ile mesaj gönderme
        self.sohbet.lineEdit_mesajyazmak.returnPressed.connect(self.mesajGonder)
        
        # Kapatma butonunun bağlanması
        self.sohbet.pushButton_close.clicked.connect(self.close)
        
        # Sohbet geçmişini yükleme
        self.load_chat_history()

    # Sistem mesajı kutusu oluşturucu
    def create_system_message_box(self, username, parent_layout=None):
        if not username or not username.strip():
            return
        group_box = QGroupBox()
        group_box.setFixedWidth(250)
        group_box.setStyleSheet("""
            QGroupBox {
                border-radius: 20px;
                background-color: rgba(204, 255, 255, 0.5);
                border: 2px solid rgba(180, 220, 255, 0.8);
                min-height: 40px;
                max-height: 60px;
            }
        """)
        layout = QVBoxLayout(group_box)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)
        # Emoji ve boşluk ekleme
        message = "sohbete katıldı!"
        print(username)
        msg_label = QLabel(message)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet("""
            QLabel {
                color: #333;
                font-size: 14px;
                font-family: 'Poppins', 'Segoe UI', sans-serif;
                padding: 2px 0;
                text-align: left;
                background: transparent;
            }
        """)
        msg_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(msg_label)
        msg_label.adjustSize()
        group_box.setMinimumHeight(msg_label.height() + 24)
        group_box.setMaximumHeight(msg_label.height() + 60)
        if parent_layout:
            parent_layout.addWidget(group_box)
        else:
            self.scroll_layout.addWidget(group_box, alignment=Qt.AlignLeft)
        if not parent_layout:
            self.scroll_area.verticalScrollBar().setValue(self.scroll_area.verticalScrollBar().maximum())
        return group_box

    def create_message_box(self, message, is_sent=True, is_translation=False, target_language=None, parent_layout=None, username=None):
        if not message or not message.strip():
            return
            
        system_keywords = ["sohbete katıldı", "birleşti", "katıldı!", "left the chat", "joined the chat", "sohbete girdi", "sohbete ayrıldı"]
        is_system_message = any(kw in message.lower() for kw in system_keywords)
        if is_system_message and not is_sent:
            import re
            patterns = [
                r"([a-zA-Z0-9_]+) sohbete katıldı",
                r"([a-zA-Z0-9_]+) joined the chat",
                r"([a-zA-Z0-9_]+) sohbete girdi",
                r"([a-zA-Z0-9_]+) sohbete ayrıldı",
                r"([a-zA-Z0-9_]+) left the chat"
            ]
            username = None
            for pattern in patterns:
                match = re.search(pattern, message)
                if match:
                    username = match.group(1)
                    break
            if not username:
                username = message.split()[0]
            return self.create_system_message_box(username, parent_layout)

        group_box = QGroupBox()
        char_count = len(message)
        min_width = 150
        max_width = 380
        width = min(max(min_width + char_count * 7, min_width), max_width)
        group_box.setFixedWidth(width)
        
        # Ana container için stil
        group_box.setStyleSheet("""
            QGroupBox {
                border-radius: 20px;
                background-color: rgb(255, 255, 255);
                min-height: 60px;
                max-height: 200px;
            }
        """)
        
        layout = QVBoxLayout(group_box)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)

        # Mesaj metni için QTextEdit
        msg_text = QTextEdit()
        msg_text.setReadOnly(True)
        msg_text.setText(message)
        msg_text.setMinimumHeight(40)
        msg_text.setMaximumHeight(150)
        msg_text.setStyleSheet("""
            QTextEdit {
                background-color: rgba(204, 255, 255, 0.5);
                border: 2px solid rgba(180, 220, 255, 0.8);
                border-radius: 12px;
                color: #333;
                padding: 8px;
                font-family: 'Poppins', 'Segoe UI', sans-serif;
                font-size: 14px;
                transition: background-color 0.3s, border-color 0.3s;
            }
            QTextEdit:focus {
                background-color: rgba(204, 255, 255, 0.7);
                border: 2px solid rgba(100, 150, 255, 1);
            }
            QTextEdit::placeholder {
                color: rgba(100, 100, 100, 0.7);
            }
        """)
        layout.addWidget(msg_text)

        if not is_sent and not is_system_message:
            hbox = QHBoxLayout()
            
            # Dil seçme combobox'ı
            combo = QComboBox()
            combo.setObjectName("comboBox_dil")
            diller = ["İngilizce", "Fransızca", "Almanca", "İspanyolca", "İtalyanca", "Portekizce", "Rusça", "Japonca", "Korece", "Çince", "Türkçe"]
            combo.addItems(diller)
            combo.setStyleSheet("""
                QComboBox#comboBox_dil {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(120, 170, 255, 1), stop:1 rgba(190, 100, 255, 1));
                    border: 2px solid rgba(120, 100, 255, 1);
                    border-radius: 12px;
                    color: white;
                    padding: 5px 9px;
                    font-size: 14px;
                    font-family: 'Poppins', 'Segoe UI', sans-serif;
                    transition: background-color 0.3s, box-shadow 0.3s;
                    min-height: 20px;
                }
                QComboBox#comboBox_dil:focus {
                    border: 2px solid #D946EF;
                    outline: none;
                    box-shadow: 0px 4px 15px rgba(200, 175, 255, 0.4);
                }
                QComboBox#comboBox_dil:hover {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(140, 190, 255, 1), stop:1 rgba(210, 130, 255, 1));
                    box-shadow: 0px 4px 15px rgba(200, 175, 255, 0.4);
                }
                QComboBox#comboBox_dil QAbstractItemView {
                    background-color: rgba(255, 255, 255, 0.1);
                    color: white;
                    selection-background-color: rgba(100, 150, 255, 0.3);
                    border: none;
                }
            """)
            
            # Çeviri butonu
            btn = QPushButton("Çevir")
            btn.setObjectName("pushButton_sec")
            btn.setFixedWidth(60)
            btn.setStyleSheet("""
                QPushButton#pushButton_sec {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(100, 150, 255, 1), stop:1 rgba(180, 80, 255, 1));
                    border: 2px solid rgba(255, 255, 255, 0.2);
                    border-radius: 12px;
                    color: white;
                    padding: 8px 12px;
                    font-size: 13px;
                    transition: background-color 0.3s, box-shadow 0.3s;
                }
                QPushButton#pushButton_sec:hover {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(100, 150, 255, 0.9), stop:1 rgba(180, 80, 255, 0.4));
                    box-shadow: 0px 4px 15px rgba(200, 175, 255, 0.4);
                }
                QPushButton#pushButton_sec:focus {
                    border: 2px solid #D946EF;
                }
            """)
            
            hbox.addWidget(combo)
            hbox.addWidget(btn)
            layout.addLayout(hbox)
            
            def cevir_ve_guncelle():
                selected_language = combo.currentText()
                language_codes = {
                    "İngilizce": "en",
                    "Fransızca": "fr",
                    "Almanca": "de",
                    "İspanyolca": "es",
                    "İtalyanca": "it",
                    "Portekizce": "pt",
                    "Rusça": "ru",
                    "Japonca": "ja",
                    "Korece": "ko",
                    "Çince": "zh-CN",
                    "Türkçe": "tr"
                }
                if "]" in msg_text.toPlainText():
                    saat = msg_text.toPlainText()[msg_text.toPlainText().find("[")+1:msg_text.toPlainText().find("]")]
                    icerik = msg_text.toPlainText()[msg_text.toPlainText().find("]")+2:]
                else:
                    saat = datetime.now().strftime("%H:%M")
                    icerik = msg_text.toPlainText()
                source_lang = detect(icerik)
                target_lang = language_codes.get(selected_language)
                if source_lang != target_lang:
                    try:
                        translator = GoogleTranslator(source=source_lang, target=target_lang)
                        translated = translator.translate(icerik)
                        if translated.strip().lower() != icerik.strip().lower():
                            msg_text.setText(f"[{saat}] {translated}")
                    except Exception as e:
                        print(f"Çeviri hatası: {e}")
            btn.clicked.connect(cevir_ve_guncelle)

        if parent_layout:
            parent_layout.addWidget(group_box)
        else:
            if is_sent:
                self.scroll_layout.addWidget(group_box, alignment=Qt.AlignRight)
            else:
                self.scroll_layout.addWidget(group_box, alignment=Qt.AlignLeft)
        if not parent_layout:
            self.scroll_area.verticalScrollBar().setValue(self.scroll_area.verticalScrollBar().maximum())
        return group_box

    def set_username(self, username):
        self.username = username
        self.sohbet.label_kullaniciadi.setText(f"Kullanıcı: {username}")
        self.chat_client.send_username(username)

    def update_user_list(self, users):
        self.sohbet.listWidget_kullanicilar.clear()
        for user in users:
            if user != self.username:  # Kendi kullanıcı adını gösterme
                self.sohbet.listWidget_kullanicilar.addItem(user)
    
    def sohbetkapat(self):
        self.sohbet.groupBox_anasohbet.hide()

    def show_chat(self, item):
        selected_user = item.text().replace(" 📬", "")
        self.sohbet.groupBox_anasohbet.show()
        self.sohbet.groupBox_alinan.show()
        self.sohbet.textEdit_alinan.clear()
        self.sohbet.label_sohbetkisi.setText(selected_user)
        self.current_chat_user = selected_user
        self.sohbet.pushButton_close.clicked.connect(self.sohbetkapat)
        
        # Sadece ilk kez açılıyorsa scroll area ve layout oluştur
        if not hasattr(self, 'scroll_layout'):
            # Mesaj kutuları için scroll area
            self.scroll_area = QScrollArea(self.sohbet.groupBox_anasohbet)
            self.scroll_area.setWidgetResizable(True)
            self.scroll_area.setGeometry(10, 50, 540, 500)
            self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            
            # Mesaj kutularını içerecek widget
            self.scroll_content = QWidget()
            self.scroll_area.setWidget(self.scroll_content)
            self.scroll_layout = QVBoxLayout(self.scroll_content)
            self.scroll_layout.setAlignment(Qt.AlignTop)
            self.scroll_layout.setContentsMargins(0, 0, 0, 0)
            self.scroll_layout.setSpacing(15)
        
        # groupBox_alinan içeriğini temizle ve layout ekle
        if self.sohbet.groupBox_alinan.layout() is not None:
            for i in reversed(range(self.sohbet.groupBox_alinan.layout().count())):
                widget = self.sohbet.groupBox_alinan.layout().itemAt(i).widget()
                if widget:
                    widget.setParent(None)
            vbox = self.sohbet.groupBox_alinan.layout()
        else:
            vbox = QVBoxLayout()
            self.sohbet.groupBox_alinan.setLayout(vbox)
        
        # Mesaj kutusu
        self.create_message_box("", is_sent=False, parent_layout=vbox)
        
        # Altına dil seçme ve çeviri butonu
        hbox = QHBoxLayout()
        self.sohbet.comboBox_dil.setParent(None)
        self.sohbet.pushButton_sec.setParent(None)
        hbox.addWidget(self.sohbet.comboBox_dil)
        hbox.addWidget(self.sohbet.pushButton_sec)
        vbox.addLayout(hbox)

    def send_message(self):
        message = self.sohbet.lineEdit_mesajyazmak.text()
        if message and self.username:
            timestamp = datetime.now().strftime("%H:%M")
            selected_language = self.sohbet.comboBox_gonderceviri.currentText()
            language_codes = {
                "İngilizce": "en",
                "Fransızca": "fr",
                "Almanca": "de",
                "İspanyolca": "es",
                "İtalyanca": "it",
                "Portekizce": "pt",
                "Rusça": "ru",
                "Japonca": "ja",
                "Korece": "ko",
                "Çince": "zh-CN",
                "Türkçe": "tr"
            }
            
            # Mesajı çevir
            translated_message = None
            try:
                # Hedef dili al
                target_lang = language_codes.get(selected_language)
                
                # Çeviri yapılacak mı kontrol et
                if selected_language != "Türkçe":
                    # Türkçe'den başka dile çevir
                    translator = GoogleTranslator(source="tr", target=target_lang)
                    translated_message = translator.translate(message)
                elif selected_language == "Türkçe":
                    # Eğer Türkçe seçiliyse ve mesaj Türkçe değilse çevir
                    try:
                        source_lang = detect(message)
                        if source_lang != "tr":
                            translator = GoogleTranslator(source=source_lang, target="tr")
                            translated_message = translator.translate(message)
                    except:
                        pass
                
                # Çeviri başarısız olduysa orijinal mesajı kullan
                if not translated_message:
                    translated_message = message
                    
            except Exception as e:
                print(f"Çeviri hatası: {e}")
                translated_message = message

            # Mesajı gönder
            display_message = f"[{timestamp}] {translated_message}"
            full_message = f"[{timestamp}] {self.username}: {translated_message}"

            # Önce mesajı kendimize göster
            self.create_message_box(display_message, is_sent=True)
            
            # Sonra mesajı gönder
            self.chat_client.send_message(full_message)
            self.sohbet.lineEdit_mesajyazmak.clear()
            
            # Okunmamış mesaj işaretini güncelle
            for i in range(self.sohbet.listWidget_kullanicilar.count()):
                item = self.sohbet.listWidget_kullanicilar.item(i)
                if item.text().replace(" 📬", "") != self.username:
                    item.setText(f"{item.text().replace(' 📬', '')} 📬")

    def translate_message(self, message, target_language, timestamp=None):
        try:
            language_codes = {
                "İngilizce": "en",
                "Fransızca": "fr",
                "Almanca": "de",
                "İspanyolca": "es",
                "İtalyanca": "it",
                "Portekizce": "pt",
                "Rusça": "ru",
                "Japonca": "ja",
                "Korece": "ko",
                "Çince": "zh-CN",
                "Türkçe": "tr"
            }
            source_lang = detect(message)
            target_lang = language_codes.get(target_language)
            if source_lang != target_lang:
                translator = GoogleTranslator(source=source_lang, target=target_lang)
                translated_message = translator.translate(message)
                if translated_message and translated_message != message:
                    if not timestamp:
                        timestamp = datetime.now().strftime("%H:%M")
                    translation_display = f"[{timestamp}] {translated_message}"
                    self.create_message_box(translation_display, is_sent=True, is_translation=True, target_language=target_lang)
        except Exception as e:
            print(f"Çeviri hatası: {e}")



    def display_message(self, message):
        try:
            # Sadece bir kez saat göster
            if message.count("]") > 1:
                timestamp = message[message.find("[")+1:message.find("]")]
                content = message[message.rfind("]")+2:]
            else:
                timestamp = message[message.find("[")+1:message.find("]")]
                content = message[message.find("]")+2:]

            # Sistem mesajı ise düzgün göster
            system_keywords = ["sohbete katıldı", "birleşti", "katıldı!", 
                            "left the chat", "joined the chat", "sohbete girdi", "sohbete ayrıldı"]
            is_system_message = any(kw in content.lower() for kw in system_keywords)
            
            if is_system_message:
                # Kullanıcı adını düzenli ifade ile ayır
                match = re.match(r"^(.*?) (sohbete katıldı|birleşti|katıldı!|left the chat|joined the chat|sohbete girdi|sohbete ayrıldı)", content)
                if match:
                    username = match.group(1).strip()
                    display_message = f"{self.username } sohbete katıldı!"
                    self.create_message_box(display_message, is_sent=False, username=username)
                else:
                    self.create_message_box(content, is_sent=False)
            else:
                # Normal mesaj için kullanıcı adı ve mesaj içeriğini ayır
                username = None
                message_content = content.strip()
                if ": " in content:
                    username, message_content = content.split(": ", 1)
                    message_content = message_content.strip()
                
                # Mesajı göster
                if username:
                    display_message = f"[{timestamp}] {username}: {message_content}"
                else:
                    display_message = f"[{timestamp}] {message_content}"
                
                # Mesajı gönderen kişi ise sağa, değilse sola hizala
                is_sent = username == self.username
                
                # Eğer bu bizim gönderdiğimiz bir mesaj değilse göster
                if not is_sent:
                    self.create_message_box(display_message, is_sent=False)
            
            self.update_comboBox_dil()
            self.sohbet.textEdit_alinan.setText(display_message)
        except Exception as e:
            print(f"Error displaying message: {e}")
            self.create_message_box(message, is_sent=False)


    def update_comboBox_dil(self):
        # Her yeni mesajda diller güncellensin
        diller = ["İngilizce", "Fransızca", "Almanca", "İspanyolca", "İtalyanca", "Portekizce", "Rusça", "Japonca", "Korece", "Çince", "Türkçe"]
        self.sohbet.comboBox_dil.clear()
        self.sohbet.comboBox_dil.addItems(diller)

    def translate_received_message_groupbox_alinan(self):
        try:
            message = self.sohbet.textEdit_alinan.toPlainText()
            selected_language = self.sohbet.comboBox_dil.currentText()
            
            # Mesajı parçalara ayır
            if "[" in message and "]" in message:
                timestamp = message[message.find("[")+1:message.find("]")]
                content = message[message.find("]")+2:]
            else:
                timestamp = datetime.now().strftime("%H:%M")
                content = message

            # Kullanıcı adını ayır (eğer varsa)
            username = None
            message_content = content.strip()
            if ": " in content:
                username, message_content = content.split(": ", 1)
                message_content = message_content.strip()

            # Sistem mesajı kontrolü
            system_keywords = ["sohbete katıldı", "birleşti", "katıldı!", "left the chat", "joined the chat", "sohbete girdi", "sohbete ayrıldı"]
            is_system_message = any(kw in message_content.lower() for kw in system_keywords)

            if not is_system_message:
                language_codes = {
                    "İngilizce": "en",
                    "Fransızca": "fr",
                    "Almanca": "de",
                    "İspanyolca": "es",
                    "İtalyanca": "it",
                    "Portekizce": "pt",
                    "Rusça": "ru",
                    "Japonca": "ja",
                    "Korece": "ko",
                    "Çince": "zh-CN",
                    "Türkçe": "tr"
                }

                # Sadece mesaj içeriğini çevir
                translated_content = message_content
                if selected_language != "Türkçe":
                    try:
                        # Kaynak dili tespit et
                        source_lang = detect(message_content)
                        target_lang = language_codes.get(selected_language)
                        
                        # Eğer kaynak dil tespit edilemezse varsayılan olarak Fransızca kabul et
                        if source_lang == 'unknown':
                            source_lang = 'fr'
                            
                        if source_lang != target_lang:
                            # Önce Türkçe'ye çevir
                            translator_to_tr = GoogleTranslator(source=source_lang, target='tr')
                            tr_message = translator_to_tr.translate(message_content)
                            
                            # Sonra hedef dile çevir
                            translator_to_target = GoogleTranslator(source='tr', target=target_lang)
                            translated_content = translator_to_target.translate(tr_message)
                            
                            # Eğer çeviri başarısız olursa orijinal mesajı kullan
                            if not translated_content:
                                translated_content = message_content
                    except Exception as e:
                        print(f"Çeviri hatası: {e}")
                        translated_content = message_content

                # Çevrilmiş mesajı birleştir
                if username:
                    translation_display = f"[{timestamp}] {username}: {translated_content}"
                else:
                    translation_display = f"[{timestamp}] {translated_content}"

                self.sohbet.textEdit_alinan.setText(translation_display)
        except Exception as e:
            print(f"Çeviri hatası: {e}")

    def load_chat_history(self):
        # Sohbet geçmişini dosyadan yükleme
        try:
            if os.path.exists('chat_history.json'):
                with open('chat_history.json', 'r', encoding='utf-8') as f:
                    self.chat_history = json.load(f)
        except Exception as e:
            print(f"Sohbet geçmişi yüklenirken hata oluştu: {e}")

    def save_chat_history(self):
        # Sohbet geçmişini dosyaya kaydetme
        try:
            with open('chat_history.json', 'w', encoding='utf-8') as f:
                json.dump(self.chat_history, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Sohbet geçmişi kaydedilirken hata oluştu: {e}")

    def mesajGonder(self):
        # Mesaj gönderme fonksiyonu
        mesaj = self.sohbet.lineEdit_mesajyazmak.text().strip()
        if not mesaj:
            return

        # Mesaj kutusunun temizlenmesi
        self.sohbet.lineEdit_mesajyazmak.clear()

        # Mesajın sohbet geçmişine eklenmesi
        if self.username not in self.chat_history:
            self.chat_history[self.username] = []
        
        self.chat_history[self.username].append({
            "message": mesaj,
            "timestamp": datetime.now().strftime("%H:%M")
        })

        # Sohbet geçmişinin kaydedilmesi
        self.save_chat_history()

        # Mesaj kutusunun oluşturulması
        msg_box = QFrame()
        msg_box.setObjectName("msgBox")
        msg_box.setStyleSheet("""
            #msgBox {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                stop:0 rgba(100, 150, 255, 0.8), stop:1 rgba(180, 80, 255, 0.8));
                border-radius: 15px;
                padding: 10px;
                margin: 5px;
            }
        """)

        # Mesaj düzeni
        layout = QVBoxLayout(msg_box)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(2)

        # Kullanıcı adı etiketi
        username_label = QLabel(self.username)
        username_label.setStyleSheet("""
            QLabel {
                color: white;
                font-weight: bold;
                font-size: 12px;
                background-color: transparent;
            }
        """)
        layout.addWidget(username_label)

        # Mesaj içeriği
        message_label = QLabel(mesaj)
        message_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 14px;
                background-color: transparent;
            }
        """)
        message_label.setWordWrap(True)
        layout.addWidget(message_label)

        # Zaman etiketi
        time_label = QLabel(datetime.now().strftime("%H:%M"))
        time_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 0.7);
                font-size: 10px;
                background-color: transparent;
            }
        """)
        time_label.setAlignment(Qt.AlignRight)
        layout.addWidget(time_label)

        # Mesaj kutusunun sohbet alanına eklenmesi
        self.sohbet.verticalLayout_mesajlar.addWidget(msg_box)
        
        # Otomatik kaydırma
        self.sohbet.scrollArea.verticalScrollBar().setValue(
            self.sohbet.scrollArea.verticalScrollBar().maximum()
        )

    def closeEvent(self, event):
        # Pencere kapatılırken sohbet geçmişini kaydetme
        self.save_chat_history()
        event.accept()

# Uygulamanın başlatılması
if __name__ == "__main__":
    app = QApplication([])
    pencere = sohbetmain()
    pencere.show()
    app.exec_()