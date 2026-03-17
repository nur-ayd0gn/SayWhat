from PyQt5.QtWidgets import *
from giris import Ui_MainWindow
from datetime import datetime
from sohbet_main import sohbetmain
from PyQt5.QtCore import QDate
from server import ChatServer

class girismain(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.giris = Ui_MainWindow()
        self.giris.setupUi(self)
        self.sohbetmainac = sohbetmain()
        self.giris.dateEdit.setDate(QDate.currentDate())
        self.giris.groupBox_kayit.hide()
        self.giris.pushButton_geriDon.hide()
        self.giris.pushButton_kayit.show()
        self.giris.pushButton_kayit_2.hide()
        self.giris.pushButton_kayit.clicked.connect(self.KayitPanel)
        self.giris.pushButton_geriDon.clicked.connect(self.giriseYonlendir)
        self.giris.pushButton_kayit_2.clicked.connect(self.kayitbilgileri)
        self.kullanici_bilgileri = {}
        self.giris.pushButton_giris.clicked.connect(self.girisYap)

    def KayitPanel(self):
        self.giris.groupBox_kayit.show()
        self.giris.pushButton_geriDon.show()
        self.giris.pushButton_giris.hide()
        self.giris.groupBox_giris.hide()
        self.giris.pushButton_kayit.hide()
        self.giris.pushButton_kayit_2.show()

    def kayitbilgileri(self):
        try:
            isim = self.giris.lineEdit_isim.text().strip()
            soyisim = self.giris.lineEdit_soyisim.text().strip()
            kullanici_adi = self.giris.lineEdit_kad.text().strip()
            sifre = self.giris.lineEdit_ksifre.text().strip()
            dogum_tarihi_qdate = self.giris.dateEdit.date()
            dogum_tarihi = dogum_tarihi_qdate.toPyDate()
            bugun = datetime.today().date()
            
            if not all([isim, soyisim, kullanici_adi, sifre]):
                raise ValueError("Lütfen tüm alanları doldurun.")

            if kullanici_adi in self.kullanici_bilgileri:
                raise ValueError("Bu kullanıcı zaten sistemde kayıtlı.")

            yas = bugun.year - dogum_tarihi.year - ((bugun.month, bugun.day) < (dogum_tarihi.month, dogum_tarihi.day))
            if yas < 18:
                raise ValueError("Kayıt olmak için en az <br/> 18 yaşında olmalısınız.")

            turkce_karakterler = "ığüşöçİĞÜŞÖÇ"
            if any(char in sifre for char in turkce_karakterler):
                raise ValueError("Şifrede Türkçe karakter kullanılamaz!")

            self.kullanici_bilgileri[kullanici_adi] = {
                "isim": isim,
                "soyisim": soyisim,
                "sifre": sifre,
                "dogum_tarihi": dogum_tarihi
            }
            bilgi_mesaji = f"""
            <div style='text-align: center;'>
                <h2 style='color: #D946EF; margin-bottom: 15px;'>🎉 Kayıt Başarılı! 🎉</h2>
                <div style='background-color: rgba(255, 255, 255, 0.9); padding: 15px; border-radius: 10px; margin: 10px;'>
                    <p style='color: #333; font-size: 16px; background-color: rgba(255, 255, 255, 0.0);'><b>İsim:</b>{isim}</p>
                    <p style='color: #333; margin: 5px 0;'><b>Soyisim:</b> {soyisim}</p>
                    <p style='color: #333; margin: 5px 0;'><b>Kullanıcı Adı:</b> {kullanici_adi}</p>
                    <p style='color: #333; margin: 5px 0;'><b>Doğum Tarihi:</b> {dogum_tarihi.strftime('%d.%m.%Y')}</p>
                </div>
                <p style='color: #666; margin-top: 10px;'>Sohbete başlamak için giriş yapabilirsiniz.</p>
            </div>
            """

            msg = QMessageBox()
            msg.setWindowTitle("Kayıt Tamamlandı")
            msg.setText(bilgi_mesaji)
            msg.setStyleSheet("""
                QMessageBox {
                    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(200, 230, 255, 1), stop:1 rgba(240, 210, 255, 1));
                }
                QMessageBox QLabel {
                    min-width: 300px;
                    min-height: 200px;
                }
                QPushButton {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(100, 150, 255, 1), stop:1 rgba(180, 80, 255, 1));
                    border: none;
                    border-radius: 15px;
                    color: white;
                    padding: 8px 16px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(120, 170, 255, 1), stop:1 rgba(200, 100, 255, 1));
                }
            """)
            msg.exec_()

            self.giris.lineEdit_isim.clear()
            self.giris.lineEdit_soyisim.clear()
            self.giris.lineEdit_kad.clear()
            self.giris.lineEdit_ksifre.clear()
            self.giris.dateEdit.setDate(QDate.currentDate())

        except ValueError as e:
            msg = QMessageBox()
            msg.setWindowTitle("Hata")
            msg.setText(f"""
                <div style='text-align: center;'>
                    <h3 style='color: #FF4444; margin-bottom: 10px;'>⚠️ Hata!</h3>
                    <p style='color: #333;'>{str(e)}</p>
                </div>
            """)
            msg.setStyleSheet("""
                QMessageBox {
                    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(255, 230, 230, 1), stop:1 rgba(255, 210, 210, 1));
                }
                QMessageBox QLabel {
                    min-width: 250px;
                    min-height: 100px;
                }
                QPushButton {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(255, 100, 100, 1), stop:1 rgba(255, 50, 50, 1));
                    border: none;
                    border-radius: 15px;
                    color: white;
                    padding: 8px 16px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(255, 120, 120, 1), stop:1 rgba(255, 70, 70, 1));
                }
            """)
            msg.exec_()
    
    def giriseYonlendir(self):
        self.giris.groupBox_kayit.hide()
        self.giris.groupBox_giris.show()
        self.giris.pushButton_giris.show()
        self.giris.pushButton_geriDon.hide()
        self.giris.pushButton_kayit.show()
        self.giris.pushButton_kayit_2.hide()

    def girisYap(self):
        try:
            kullanici_adi_giris = self.giris.lineEdit_girisad.text().strip()
            sifre_giris = self.giris.lineEdit_girissifre.text().strip()
            
            if not kullanici_adi_giris or not sifre_giris:
                raise ValueError("Kullanıcı adı ve şifre <br/> alanları boş olamaz.")
            
            if kullanici_adi_giris in self.kullanici_bilgileri:
                kullanici = self.kullanici_bilgileri[kullanici_adi_giris]
                if kullanici["sifre"] == sifre_giris:
                    msg = QMessageBox()
                    msg.setWindowTitle("Giriş Başarılı")
                    msg.setText(f"""
                        <div style='text-align: center;'>
                            <h2 style='color: #D946EF; margin-bottom: 15px;'>✨ Hoş Geldiniz! ✨</h2>
                            <div style='background-color: rgba(255, 255, 255, 0.9); padding: 15px; border-radius: 10px; margin: 10px;'>
                                <p style='color: #333; font-size: 16px; background-color: rgba(255, 255, 255, 0.0);'><b>{kullanici['isim']}</b></p>
                                <p style='color: #666;'>Sohbete başlamak için hazırsınız!</p>
                            </div>
                        </div>
                    """)
                    msg.setStyleSheet("""
                        QMessageBox {
                            background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                            stop:0 rgba(200, 230, 255, 1), stop:1 rgba(240, 210, 255, 1));
                        }
                        QMessageBox QLabel {
                            min-width: 300px;
                            min-height: 150px;
                        }
                        QPushButton {
                            background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                            stop:0 rgba(100, 150, 255, 1), stop:1 rgba(180, 80, 255, 1));
                            border: none;
                            border-radius: 15px;
                            color: white;
                            padding: 8px 16px;
                            font-size: 14px;
                            font-weight: bold;
                        }
                        QPushButton:hover {
                            background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                            stop:0 rgba(120, 170, 255, 1), stop:1 rgba(200, 100, 255, 1));
                        }
                    """)
                    msg.exec_()

                    self.sohbetmainac.set_username(kullanici_adi_giris)
                    self.hide()
                    self.sohbetmainac.show()
                else:
                    raise ValueError("Kullanıcı adı veya şifre hatalı.")
            else:
                raise ValueError("Kullanıcı bulunamadı.")
            
        except ValueError as e:
            msg = QMessageBox()
            msg.setWindowTitle("Giriş Hatası")
            msg.setText(f"""
                <div style='text-align: center;'>
                    <h3 style='color: #FF4444; margin-bottom: 10px;'>⚠️ Hata!</h3>
                    <p style='color: #333;'>{str(e)}</p>
                </div>
            """)
            msg.setStyleSheet("""
                QMessageBox {
                    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(255, 230, 230, 1), stop:1 rgba(255, 210, 210, 1));
                }
                QMessageBox QLabel {
                    min-width: 250px;
                    min-height: 100px;
                }
                QPushButton {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(255, 100, 100, 1), stop:1 rgba(255, 50, 50, 1));
                    border: none;
                    border-radius: 15px;
                    color: white;
                    padding: 8px 16px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                    stop:0 rgba(255, 120, 120, 1), stop:1 rgba(255, 70, 70, 1));
                }
            """)
            msg.exec_()

app = QApplication([])
pencere = girismain()
pencere.show()
app.exec_() 