import sys
import mysql.connector
from datetime import datetime, date
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QMessageBox, QMainWindow,
                             QTableWidget, QTableWidgetItem, QHeaderView, 
                             QComboBox, QCheckBox, QSpinBox, QFormLayout, QFrame, 
                             QStackedWidget, QGroupBox, QDateEdit, QDoubleSpinBox)
from PyQt6.QtCore import Qt, QDate, pyqtSignal
from PyQt6.QtGui import QFont, QColor

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '19752004', 
    'database': 'veritabani_proje'
}


STYLESHEET = """
    QMainWindow { background-color: #f4f6f9; color: #333333; }
    QWidget { font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; color: #333333; }
    
    QLineEdit, QComboBox, QSpinBox, QDateEdit, QDoubleSpinBox {
        background-color: #ffffff; color: #000000; border: 1px solid #ced4da; padding: 6px;
    }
    
    QTableWidget { background-color: white; border: 1px solid #ced4da; color: #000000; }
    QHeaderView::section { background-color: #e9ecef; color: #000000; padding: 6px; font-weight: bold; }
    
    QPushButton#SidebarBtn { background-color: transparent; color: #343a40; text-align: left; padding: 12px; border: none; }
    QPushButton#SidebarBtn:checked { background-color: #cbd3da; color: #007bff; font-weight: bold; }
    
    QPushButton#DangerBtn { background-color: #dc3545; color: white; }
    QPushButton#SuccessBtn { background-color: #198754; color: white; }
    
    QPushButton { background-color: #007bff; color: white; border-radius: 4px; padding: 6px; font-weight: bold; }
    
    /* Mesaj kutularının rengi bozulmasın diye zorla beyaz yapıyoruz */
    QMessageBox { background-color: #ffffff; color: #000000; }
    QMessageBox QLabel { color: #000000; background-color: transparent; }
"""

class DatabaseManager:
    @staticmethod
    def get_conn():
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except mysql.connector.Error as err:
            print(f"Bağlantı Hatası: {err}")
            return None

    @staticmethod
    def login(user, pwd):
        conn = DatabaseManager.get_conn()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT ID, KullaniciAdi FROM KULLANICI WHERE KullaniciAdi=%s AND Sifre=%s", (user, pwd))
                return cursor.fetchone()
            except mysql.connector.Error:
                return None
            finally:
                conn.close()
        return None

    @staticmethod
    def execute_query(sql, params=None):
        conn = DatabaseManager.get_conn()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute(sql, params or ())
                conn.commit()
                return True, "İşlem Başarılı"
            except mysql.connector.Error as err:
                return False, str(err)
            finally:
                conn.close()
        return False, "Bağlantı hatası"

    @staticmethod
    def get_data(sql, params=None):
        conn = DatabaseManager.get_conn()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute(sql, params or ())
                return cursor.fetchall()
            except mysql.connector.Error:
                return []
            finally:
                conn.close()
        return []

    @staticmethod
    def call_procedure(proc_name, args):
        conn = DatabaseManager.get_conn()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.callproc(proc_name, args)
                conn.commit()
                return True, "İşlem Başarılı"
            except mysql.connector.Error as err:
                return False, str(err)
            finally:
                conn.close()
        return False, "Bağlantı yok"

    @staticmethod
    def call_procedure_fetch(proc_name, args):
        conn = DatabaseManager.get_conn()
        results = []
        if conn:
            try:
                cursor = conn.cursor()
                cursor.callproc(proc_name, args)
                for res in cursor.stored_results():
                    results = res.fetchall()
                return results
            except mysql.connector.Error:
                return []
            finally:
                conn.close()
        return []

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kütüphane Sistemi")
        self.setGeometry(100, 100, 450, 350)
        self.setStyleSheet(STYLESHEET)
        
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        container = QFrame()
        container.setStyleSheet("background-color: white; border-radius: 8px; border: 1px solid #ddd;")
        container.setFixedWidth(350)
        
        layout = QVBoxLayout(container)
        
        lbl_title = QLabel("Kütüphane Yönetim")
        lbl_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.user = QLineEdit()
        self.user.setPlaceholderText("Kullanıcı Adı")
        self.user.setMinimumHeight(40)

        self.pwd = QLineEdit()
        self.pwd.setPlaceholderText("Şifre")
        self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd.setMinimumHeight(40)
        
        btn = QPushButton("GİRİŞ")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(45)
        btn.setStyleSheet("background-color: #0d6efd; color: white; font-weight: bold; border-radius: 5px;")
        btn.clicked.connect(self.check_login)
        
        layout.addWidget(lbl_title)
        layout.addWidget(self.user)
        layout.addWidget(self.pwd)
        layout.addWidget(btn)
        main_layout.addWidget(container)

    def check_login(self):
        res = DatabaseManager.login(self.user.text(), self.pwd.text())
        if res:
            self.main = MainWindow(res[0], res[1])
            self.main.show()
            self.close()
        else:
            QMessageBox.warning(self, "Hata", "Kullanıcı adı veya şifre hatalı!")

class MainWindow(QMainWindow):
    def __init__(self, user_id, user_name):
        super().__init__()
        self.user_id = user_id
        self.setWindowTitle("Kütüphane Yönetim Sistemi - Final Projesi")
        self.setGeometry(100, 100, 1300, 850)
        self.setStyleSheet(STYLESHEET)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        sidebar = QFrame()
        sidebar.setFixedWidth(240)
        sidebar.setStyleSheet("background-color: #f8f9fa; border-right: 1px solid #dee2e6;")
        sb_layout = QVBoxLayout(sidebar)
        
        lbl_user = QLabel(f"Kullanıcı:\n{user_name}")
        lbl_user.setStyleSheet("padding: 20px; font-weight: bold;")
        lbl_user.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb_layout.addWidget(lbl_user)

        self.pages = QStackedWidget()
        
        self.page_dash = DashboardPage()
        self.page_uye = MemberPage()
        self.page_kitap = BookPage()
        self.page_odunc = BorrowPage(user_id)
        self.page_iade = ReturnPage()
        self.page_ceza = FinePage()
        self.page_rapor = ReportPage()
        self.page_sorgu = DynamicQueryPage()

        self.pages.addWidget(self.page_dash)
        self.pages.addWidget(self.page_uye)
        self.pages.addWidget(self.page_kitap)
        self.pages.addWidget(self.page_odunc)
        self.pages.addWidget(self.page_iade)
        self.pages.addWidget(self.page_ceza)
        self.pages.addWidget(self.page_rapor)
        self.pages.addWidget(self.page_sorgu)

        navs = [("Ana Menü", 0), ("Üye Yönetimi", 1), ("Kitap Yönetimi", 2), 
                ("Ödünç İşlemleri", 3), ("İade Alma", 4), ("Cezalar & Borç", 5),
                ("Raporlar", 6), ("Dinamik Sorgu", 7)]
        
        for title, idx in navs:
            btn = QPushButton(title)
            btn.setObjectName("SidebarBtn")
            btn.setCheckable(True)
            if idx == 0: btn.setChecked(True)
            btn.clicked.connect(lambda ch, i=idx, b=btn: self.switch_page(i, b))
            sb_layout.addWidget(btn)
        
        sb_layout.addStretch()
        btn_cikis = QPushButton("Çıkış")
        btn_cikis.setObjectName("SidebarBtn")
        btn_cikis.setStyleSheet("color: #dc3545;")
        btn_cikis.clicked.connect(self.close)
        sb_layout.addWidget(btn_cikis)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.pages)
        
        self.page_ceza.debt_paid_signal.connect(self.page_uye.load_members)
        self.page_ceza.debt_paid_signal.connect(self.page_ceza.load_debtors)
        self.page_ceza.debt_paid_signal.connect(self.page_dash.refresh)

    def switch_page(self, index, sender):
        for w in self.findChildren(QPushButton):
            if w.objectName() == "SidebarBtn" and w != sender: w.setChecked(False)
        sender.setChecked(True)
        self.pages.setCurrentIndex(index)
        curr = self.pages.currentWidget()
        if hasattr(curr, "refresh"): curr.refresh()

class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        l.addWidget(QLabel("Genel Durum Özeti"))
        self.stats_layout = QHBoxLayout()
        l.addLayout(self.stats_layout)
        l.addStretch()
        self.refresh()

    def refresh(self):
        while self.stats_layout.count():
            item = self.stats_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            
        queries = [
            ("Toplam Üye", "SELECT COUNT(*) FROM UYE"),
            ("Borçlu Üye", "SELECT COUNT(*) FROM UYE WHERE ToplamBorc > 0"),
            ("Toplam Kitap", "SELECT IFNULL(SUM(ToplamAdet),0) FROM KITAP"),
            ("Aktif Ödünç", "SELECT COUNT(*) FROM ODUNC WHERE TeslimTarihi IS NULL")
        ]
        
        for title, sql in queries:
            grp = QGroupBox(title)
            v = QVBoxLayout()
            res = DatabaseManager.get_data(sql)
            val = str(res[0][0]) if res else "0"
            lbl = QLabel(val)
            lbl.setFont(QFont("Arial", 28, QFont.Weight.Bold))
            lbl.setStyleSheet("color: #007bff;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v.addWidget(lbl)
            grp.setLayout(v)
            self.stats_layout.addWidget(grp)

class MemberPage(QWidget):
    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        
        grp = QGroupBox("Yeni Üye Ekle")
        gl = QHBoxLayout()
        self.inputs = {}
        for key in ["Ad", "Soyad", "Telefon", "Email"]:
            inp = QLineEdit()
            inp.setPlaceholderText(key)
            self.inputs[key] = inp
            gl.addWidget(inp)
        
        btn_add = QPushButton("Kaydet")
        btn_add.clicked.connect(self.add_member)
        gl.addWidget(btn_add)
        grp.setLayout(gl)
        l.addWidget(grp)
        
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "Ad", "Soyad", "Telefon", "Email", "Borç"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.table)
        
        btn_del = QPushButton("Seçili Üyeyi Sil")
        btn_del.setObjectName("DangerBtn")
        btn_del.clicked.connect(self.del_member)
        l.addWidget(btn_del)
        self.refresh()

    def refresh(self):
        self.load_members()

    def add_member(self):
        vals = [self.inputs[k].text() for k in self.inputs]
        if not all(vals): return
        res, msg = DatabaseManager.execute_query(
            "INSERT INTO UYE (Ad, Soyad, Telefon, Email) VALUES (%s, %s, %s, %s)", tuple(vals))
        if res:
            self.load_members()
            for inp in self.inputs.values(): inp.clear()
        else:
            QMessageBox.critical(self, "Hata", msg)

    def del_member(self):
        r = self.table.currentRow()
        if r < 0: return
        uid = self.table.item(r, 0).text()
        
        res, msg = DatabaseManager.execute_query("DELETE FROM UYE WHERE ID=%s", (uid,))
        if not res:
            if "borcu var" in msg.lower():
                QMessageBox.warning(self, "Engellendi", "Bu üyenin borcu var, silinemez! (Trigger)")
            elif "kitaplar var" in msg.lower():
                QMessageBox.warning(self, "Engellendi", "Teslim etmediği kitaplar var!")
            else:
                QMessageBox.critical(self, "Hata", msg)
        else:
            self.load_members()

    def load_members(self):
        self.table.setRowCount(0)
        rows = DatabaseManager.get_data("SELECT ID, Ad, Soyad, Telefon, Email, ToplamBorc FROM UYE")
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                if c == 5 and float(val) > 0:
                    item.setForeground(QColor("red"))
                    item.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                self.table.setItem(r, c, item)

class BookPage(QWidget):
    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        
        grp = QGroupBox("Kitap Ekle")
        gl = QHBoxLayout()
        self.ad = QLineEdit(); self.ad.setPlaceholderText("Kitap Adı")
        self.yazar = QLineEdit(); self.yazar.setPlaceholderText("Yazar")
        self.cat = QComboBox()
        self.adet = QSpinBox(); self.adet.setRange(1, 1000)
        btn = QPushButton("Ekle")
        btn.clicked.connect(self.add)
        
        gl.addWidget(self.ad); gl.addWidget(self.yazar); gl.addWidget(self.cat); gl.addWidget(self.adet); gl.addWidget(btn)
        grp.setLayout(gl)
        l.addWidget(grp)
        
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "Kitap Adı", "Yazar", "Kategori", "Stok", "Mevcut"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.table)
        self.refresh()

    def refresh(self):
        self.cat.clear()
        for c in DatabaseManager.get_data("SELECT ID, KategoriAdi FROM KATEGORI"):
            self.cat.addItem(c[1], c[0])
            
        self.table.setRowCount(0)
        rows = DatabaseManager.get_data("""
            SELECT K.ID, K.KitapAdi, K.Yazar, C.KategoriAdi, K.ToplamAdet, K.MevcutAdet 
            FROM KITAP K JOIN KATEGORI C ON K.KategoriID=C.ID
        """)
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row): self.table.setItem(r, c, QTableWidgetItem(str(val)))

    def add(self):
        if not self.ad.text(): return
        sql = "INSERT INTO KITAP (KitapAdi, Yazar, KategoriID, ToplamAdet, MevcutAdet) VALUES (%s,%s,%s,%s,%s)"
        DatabaseManager.execute_query(sql, (self.ad.text(), self.yazar.text(), self.cat.currentData(), self.adet.value(), self.adet.value()))
        self.refresh()


class BorrowPage(QWidget):
    def __init__(self, admin_id):
        super().__init__()
        self.admin_id = admin_id
        l = QVBoxLayout(self)
        
        grp = QGroupBox("Ödünç Ver")
        f = QFormLayout()
        self.cb_uye = QComboBox()
        self.cb_kitap = QComboBox()
        btn = QPushButton("Onayla")
        btn.clicked.connect(self.ver)
        
        f.addRow("Üye:", self.cb_uye)
        f.addRow("Kitap:", self.cb_kitap)
        f.addRow("", btn)
        grp.setLayout(f)
        l.addWidget(grp)
        self.refresh()

    def refresh(self):
        self.cb_uye.clear(); self.cb_kitap.clear()
        for u in DatabaseManager.get_data("SELECT ID, Ad, Soyad FROM UYE"): 
            self.cb_uye.addItem(f"{u[1]} {u[2]}", u[0])
        for k in DatabaseManager.get_data("SELECT ID, KitapAdi, MevcutAdet FROM KITAP WHERE MevcutAdet > 0"):
            self.cb_kitap.addItem(f"{k[1]} (Stok: {k[2]})", k[0])

    def ver(self):
        uid = self.cb_uye.currentData()
        kid = self.cb_kitap.currentData()
        if not uid or not kid: return
        
        res, msg = DatabaseManager.call_procedure('sp_YeniOduncVer', [uid, kid, self.admin_id])
        if res:
            QMessageBox.information(self, "Başarılı", "Kitap ödünç verildi.")
            self.refresh()
        else:
            QMessageBox.warning(self, "Hata", msg)

class ReturnPage(QWidget):
    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Üye", "Kitap", "Son Teslim", "Durum"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.table)
        
        btn = QPushButton("İade Al")
        btn.clicked.connect(self.iade)
        l.addWidget(btn)
        self.refresh()

    def refresh(self):
        self.table.setRowCount(0)
        sql = """SELECT O.ID, U.Ad, K.KitapAdi, O.SonTeslimTarihi 
                 FROM ODUNC O JOIN UYE U ON O.UyeID=U.ID JOIN KITAP K ON O.KitapID=K.ID 
                 WHERE O.TeslimTarihi IS NULL"""
        for r, row in enumerate(DatabaseManager.get_data(sql)):
            self.table.insertRow(r)
            for c, val in enumerate(row): self.table.setItem(r, c, QTableWidgetItem(str(val)))
            son_teslim = row[3]
            if son_teslim < date.today():
                self.table.item(r, 3).setForeground(QColor("red"))
                self.table.setItem(r, 4, QTableWidgetItem("GECİKTİ"))
            else:
                self.table.setItem(r, 4, QTableWidgetItem("Normal"))

    def iade(self):
        r = self.table.currentRow()
        if r < 0: return
        oid = self.table.item(r, 0).text()
        
        res, msg = DatabaseManager.call_procedure('sp_KitapTeslimAl', [oid, date.today()])
        if res:
            QMessageBox.information(self, "Başarılı", "İade alındı.")
            self.refresh()
        else:
            QMessageBox.critical(self, "Hata", msg)

class FinePage(QWidget):
    
    debt_paid_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        
        l.addWidget(QLabel("Ceza Geçmişi"))
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Üye", "Tutar", "Açıklama", "Tarih"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.table)
        
        grp = QGroupBox("Borç Ödeme")
        f = QFormLayout()
        self.cb_borclu = QComboBox()
        self.cb_borclu.currentIndexChanged.connect(self.update_amount)
        self.spin_tutar = QDoubleSpinBox()
        self.spin_tutar.setMaximum(10000)
        
        btn_ode = QPushButton("Ödeme Yap")
        btn_ode.setObjectName("SuccessBtn")
        btn_ode.clicked.connect(self.ode)
        
        f.addRow("Borçlu Üye:", self.cb_borclu)
        f.addRow("Ödenecek Tutar:", self.spin_tutar)
        f.addRow("", btn_ode)
        grp.setLayout(f)
        l.addWidget(grp)
        self.refresh()

    def refresh(self):
        self.load_history()
        self.load_debtors()

    def load_history(self):
        self.table.setRowCount(0)
        rows = DatabaseManager.get_data("SELECT U.Ad, C.Tutar, C.Aciklama, C.Tarih FROM CEZA C JOIN UYE U ON C.UyeID=U.ID ORDER BY C.Tarih DESC")
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row): self.table.setItem(r, c, QTableWidgetItem(str(val)))

    def load_debtors(self):
        self.cb_borclu.clear()
        rows = DatabaseManager.get_data("SELECT ID, Ad, Soyad, ToplamBorc FROM UYE WHERE ToplamBorc > 0")
        for r in rows:
            self.cb_borclu.addItem(f"{r[1]} {r[2]} (Borç: {r[3]} TL)", {"id": r[0], "borc": float(r[3])})

    def update_amount(self):
        data = self.cb_borclu.currentData()
        if data: self.spin_tutar.setValue(data["borc"])
        else: self.spin_tutar.setValue(0)

    def ode(self):
        data = self.cb_borclu.currentData()
        if not data: return
        res, msg = DatabaseManager.call_procedure('sp_BorcOde', [data['id'], self.spin_tutar.value()])
        if res:
            QMessageBox.information(self, "Başarılı", "Ödeme alındı.")
            self.debt_paid_signal.emit()
        else:
            QMessageBox.critical(self, "Hata", msg)

class ReportPage(QWidget):
    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        h = QHBoxLayout()
        self.cb_type = QComboBox()
        self.cb_type.addItems(["Geciken Kitaplar", "Üye Durum Özeti (SP)"])
        self.cb_uye = QComboBox()
        self.cb_uye.setVisible(False)
        self.cb_type.currentIndexChanged.connect(lambda: self.cb_uye.setVisible(self.cb_type.currentIndex() == 1))
        
        btn = QPushButton("Raporla")
        btn.clicked.connect(self.run)
        h.addWidget(self.cb_type)
        h.addWidget(self.cb_uye)
        h.addWidget(btn)
        l.addLayout(h)
        
        self.table = QTableWidget()
        l.addWidget(self.table)
        self.load_uyeler()

    def load_uyeler(self):
        for u in DatabaseManager.get_data("SELECT ID, Ad, Soyad FROM UYE"):
            self.cb_uye.addItem(f"{u[1]} {u[2]}", u[0])

    def run(self):
        rt = self.cb_type.currentText()
        self.table.clear()
        if rt == "Geciken Kitaplar":
            cols = ["Üye", "Kitap", "Son Teslim", "Gecikme (Gün)"]
            sql = """SELECT U.Ad, K.KitapAdi, O.SonTeslimTarihi, DATEDIFF(CURDATE(), O.SonTeslimTarihi)
                     FROM ODUNC O JOIN UYE U ON O.UyeID=U.ID JOIN KITAP K ON O.KitapID=K.ID 
                     WHERE O.TeslimTarihi IS NULL AND O.SonTeslimTarihi < CURDATE()"""
            rows = DatabaseManager.get_data(sql)
        else:
            cols = ["Ad", "Soyad", "Borç", "Toplam Alınan", "Elindeki", "Toplam Ceza"]
            uid = self.cb_uye.currentData()
            rows = DatabaseManager.call_procedure_fetch('sp_UyeOzetRapor', [uid])

        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.setRowCount(0)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row): self.table.setItem(r, c, QTableWidgetItem(str(val)))

class DynamicQueryPage(QWidget):
    def __init__(self):
        super().__init__()
        l = QVBoxLayout(self)
        grp = QGroupBox("Gelişmiş Kitap Sorgulama")
        f = QFormLayout()
        
        self.txt_ad = QLineEdit()
        self.txt_yazar = QLineEdit()
        self.cmb_kat = QComboBox()
        self.cmb_kat.addItem("Tümü", None)
        self.spin_min = QSpinBox(); self.spin_min.setRange(1900, 2030); self.spin_min.setValue(1900)
        self.spin_max = QSpinBox(); self.spin_max.setRange(1900, 2030); self.spin_max.setValue(2030)
        self.chk_stok = QCheckBox("Sadece Stoğu Olanlar")
        
        btn = QPushButton("Sorguyu Çalıştır")
        btn.clicked.connect(self.run)
        
        f.addRow("Kitap Adı:", self.txt_ad)
        f.addRow("Yazar:", self.txt_yazar)
        f.addRow("Kategori:", self.cmb_kat)
        f.addRow("Yıl Aralığı:", self.create_range())
        f.addRow("", self.chk_stok)
        f.addRow("", btn)
        grp.setLayout(f)
        l.addWidget(grp)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Kitap Adı", "Yazar", "Kategori", "Yıl", "Stok"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.table)
        self.refresh()

    def create_range(self):
        w = QWidget()
        hl = QHBoxLayout(w)
        hl.setContentsMargins(0,0,0,0)
        hl.addWidget(self.spin_min)
        hl.addWidget(self.spin_max)
        return w

    def refresh(self):
        for c in DatabaseManager.get_data("SELECT ID, KategoriAdi FROM KATEGORI"):
            self.cmb_kat.addItem(c[1], c[0])

    def run(self):
        sql = "SELECT K.KitapAdi, K.Yazar, C.KategoriAdi, K.BasimYili, K.MevcutAdet FROM KITAP K JOIN KATEGORI C ON K.KategoriID=C.ID WHERE 1=1"
        params = []
        if self.txt_ad.text():
            sql += " AND K.KitapAdi LIKE %s"
            params.append(f"%{self.txt_ad.text()}%")
        if self.txt_yazar.text():
            sql += " AND K.Yazar LIKE %s"
            params.append(f"%{self.txt_yazar.text()}%")
        if self.cmb_kat.currentData():
            sql += " AND K.KategoriID = %s"
            params.append(self.cmb_kat.currentData())
        sql += " AND K.BasimYili BETWEEN %s AND %s"
        params.extend([self.spin_min.value(), self.spin_max.value()])
        if self.chk_stok.isChecked():
            sql += " AND K.MevcutAdet > 0"
            
        rows = DatabaseManager.get_data(sql, tuple(params))
        self.table.setRowCount(0)
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row): self.table.setItem(r, c, QTableWidgetItem(str(val)))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginWindow()
    login.show()
    sys.exit(app.exec())