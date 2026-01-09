SET SQL_SAFE_UPDATES = 0;
SET FOREIGN_KEY_CHECKS = 0;


DROP DATABASE IF EXISTS veritabani_proje;
CREATE DATABASE veritabani_proje CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE veritabani_proje;


CREATE TABLE KULLANICI (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    KullaniciAdi VARCHAR(50) UNIQUE NOT NULL,
    Sifre VARCHAR(100) NOT NULL,
    Rol VARCHAR(20) DEFAULT 'Görevli'
);

CREATE TABLE UYE (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    Ad VARCHAR(50) NOT NULL,
    Soyad VARCHAR(50) NOT NULL,
    Telefon VARCHAR(15),
    Email VARCHAR(100) UNIQUE NOT NULL,
    ToplamBorc DECIMAL(10, 2) DEFAULT 0.00,
    KayitTarihi DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE KATEGORI (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    KategoriAdi VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE KITAP (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    KitapAdi VARCHAR(200) NOT NULL,
    Yazar VARCHAR(100) NOT NULL,
    KategoriID INT,
    Yayinevi VARCHAR(100),
    BasimYili INT,
    ToplamAdet INT NOT NULL DEFAULT 1,
    MevcutAdet INT NOT NULL DEFAULT 1,
    FOREIGN KEY (KategoriID) REFERENCES KATEGORI(ID),
    CHECK (MevcutAdet >= 0)
);

CREATE TABLE ODUNC (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    UyeID INT NOT NULL,
    KitapID INT NOT NULL,
    IslemYapanKullaniciID INT NOT NULL,
    OduncTarihi DATE NOT NULL DEFAULT (CURRENT_DATE),
    SonTeslimTarihi DATE NOT NULL,
    TeslimTarihi DATE NULL,
    FOREIGN KEY (UyeID) REFERENCES UYE(ID),
    FOREIGN KEY (KitapID) REFERENCES KITAP(ID),
    FOREIGN KEY (IslemYapanKullaniciID) REFERENCES KULLANICI(ID)
);

CREATE TABLE CEZA (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    UyeID INT NOT NULL,
    OduncID INT,
    Tutar DECIMAL(10, 2) NOT NULL,
    Aciklama VARCHAR(255),
    Tarih DATE NOT NULL DEFAULT (CURRENT_DATE),
    FOREIGN KEY (UyeID) REFERENCES UYE(ID),
    FOREIGN KEY (OduncID) REFERENCES ODUNC(ID)
);

CREATE TABLE LOG_ISLEM (
    ID INT PRIMARY KEY AUTO_INCREMENT,
    IslemTuru VARCHAR(50),
    Aciklama VARCHAR(255),
    Tarih DATETIME DEFAULT CURRENT_TIMESTAMP
);


DELIMITER //

CREATE TRIGGER TR_ODUNC_INSERT
AFTER INSERT ON ODUNC
FOR EACH ROW
BEGIN
    UPDATE KITAP SET MevcutAdet = MevcutAdet - 1 WHERE ID = NEW.KitapID;
    INSERT INTO LOG_ISLEM (IslemTuru, Aciklama)
    VALUES ('Ödünç Verme', CONCAT('KitapID: ', NEW.KitapID, ' ÜyeID: ', NEW.UyeID, ' ödünç verildi.'));
END //

CREATE TRIGGER TR_ODUNC_UPDATE_TESLIM
AFTER UPDATE ON ODUNC
FOR EACH ROW
BEGIN
    IF OLD.TeslimTarihi IS NULL AND NEW.TeslimTarihi IS NOT NULL THEN
        UPDATE KITAP SET MevcutAdet = MevcutAdet + 1 WHERE ID = NEW.KitapID;
        INSERT INTO LOG_ISLEM (IslemTuru, Aciklama)
        VALUES ('İade Alma', CONCAT('OduncID: ', NEW.ID, ' iade alındı.'));
    END IF;
END //

CREATE TRIGGER TR_CEZA_INSERT
AFTER INSERT ON CEZA
FOR EACH ROW
BEGIN
    UPDATE UYE SET ToplamBorc = ToplamBorc + NEW.Tutar WHERE ID = NEW.UyeID;
    INSERT INTO LOG_ISLEM (IslemTuru, Aciklama)
    VALUES ('Ceza Kesme', CONCAT('ÜyeID: ', NEW.UyeID, ' Tutar: ', NEW.Tutar, ' TL'));
END //

CREATE TRIGGER TR_UYE_DELETE_BLOCK
BEFORE DELETE ON UYE
FOR EACH ROW
BEGIN
    DECLARE v_AktifOdunc INT;
    SELECT COUNT(*) INTO v_AktifOdunc FROM ODUNC WHERE UyeID = OLD.ID AND TeslimTarihi IS NULL;

    IF OLD.ToplamBorc > 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'HATA: Bu üyenin borcu var, silinemez!';
    ELSEIF v_AktifOdunc > 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'HATA: Bu üyenin teslim etmediği kitaplar var, silinemez!';
    END IF;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE sp_YeniOduncVer(IN p_UyeID INT, IN p_KitapID INT, IN p_KullaniciID INT)
BEGIN
    DECLARE v_AktifSayi INT;
    DECLARE v_MevcutStok INT;

    SELECT COUNT(*) INTO v_AktifSayi FROM ODUNC WHERE UyeID = p_UyeID AND TeslimTarihi IS NULL;
    IF v_AktifSayi >= 5 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Limit Aşıldı: Üye en fazla 5 kitap alabilir.'; END IF;

    SELECT MevcutAdet INTO v_MevcutStok FROM KITAP WHERE ID = p_KitapID;
    IF v_MevcutStok <= 0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Stok Yetersiz: Kitap şu an rafta yok.'; END IF;

    INSERT INTO ODUNC (UyeID, KitapID, IslemYapanKullaniciID, OduncTarihi, SonTeslimTarihi)
    VALUES (p_UyeID, p_KitapID, p_KullaniciID, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 15 DAY));
END //

CREATE PROCEDURE sp_KitapTeslimAl(IN p_OduncID INT, IN p_TeslimTarihi DATE)
BEGIN
    DECLARE v_SonTeslim DATE;
    DECLARE v_UyeID INT;
    DECLARE v_GecikmeGun INT;
    DECLARE v_CezaTutar DECIMAL(10,2);

    SELECT SonTeslimTarihi, UyeID INTO v_SonTeslim, v_UyeID FROM ODUNC WHERE ID = p_OduncID;
    UPDATE ODUNC SET TeslimTarihi = p_TeslimTarihi WHERE ID = p_OduncID;

    IF p_TeslimTarihi > v_SonTeslim THEN
        SET v_GecikmeGun = DATEDIFF(p_TeslimTarihi, v_SonTeslim);
        SET v_CezaTutar = v_GecikmeGun * 5.00;
        INSERT INTO CEZA (UyeID, OduncID, Tutar, Aciklama, Tarih)
        VALUES (v_UyeID, p_OduncID, v_CezaTutar, CONCAT(v_GecikmeGun, ' gün gecikme'), p_TeslimTarihi);
    END IF;
END //

CREATE PROCEDURE sp_UyeOzetRapor(IN p_UyeID INT)
BEGIN
    SELECT U.Ad, U.Soyad, U.ToplamBorc,
    (SELECT COUNT(*) FROM ODUNC WHERE UyeID = p_UyeID) AS ToplamAlinan,
    (SELECT COUNT(*) FROM ODUNC WHERE UyeID = p_UyeID AND TeslimTarihi IS NULL) AS ElindekiKitap,
    (SELECT IFNULL(SUM(Tutar), 0) FROM CEZA WHERE UyeID = p_UyeID) AS ToplamCezaGecmisi
    FROM UYE U WHERE U.ID = p_UyeID;
END //

CREATE PROCEDURE sp_BorcOde(IN p_UyeID INT, IN p_OdenecekTutar DECIMAL(10,2))
BEGIN
    DECLARE v_MevcutBorc DECIMAL(10,2);
    SELECT ToplamBorc INTO v_MevcutBorc FROM UYE WHERE ID = p_UyeID;

    IF p_OdenecekTutar > v_MevcutBorc THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Hata: Ödenen miktar mevcut borçtan fazla olamaz!';
    ELSE
        UPDATE UYE SET ToplamBorc = ToplamBorc - p_OdenecekTutar WHERE ID = p_UyeID;
        INSERT INTO LOG_ISLEM (IslemTuru, Aciklama)
        VALUES ('Borç Ödeme', CONCAT('ÜyeID: ', p_UyeID, ' Ödenen: ', p_OdenecekTutar, ' TL'));
    END IF;
END //

DELIMITER ;

INSERT INTO KULLANICI (KullaniciAdi, Sifre, Rol) VALUES ('admin', '1234', 'Admin');
INSERT INTO KATEGORI (KategoriAdi) VALUES ('Roman'), ('Bilim'), ('Tarih'), ('Felsefe'), ('Psikoloji');

INSERT INTO KITAP (KitapAdi, Yazar, KategoriID, Yayinevi, BasimYili, ToplamAdet, MevcutAdet) VALUES
('Sefiller', 'Victor Hugo', 1, 'Can', 2010, 5, 5),
('Suç ve Ceza', 'Dostoyevski', 1, 'İş Bankası', 2015, 8, 8),
('Nutuk', 'Atatürk', 3, 'YKY', 2019, 20, 20),
('Dune', 'Frank Herbert', 2, 'İthaki', 2021, 10, 10),
('Simyacı', 'Paulo Coelho', 1, 'Can', 2005, 12, 12);

INSERT INTO UYE (Ad, Soyad, Telefon, Email, ToplamBorc) VALUES
('Ali', 'Veli', '555111', 'ali@mail.com', 50.00),
('Ayşe', 'Yılmaz', '555222', 'ayse@mail.com', 0),
('Mehmet', 'Demir', '555333', 'mehmet@mail.com', 20.00),
('Fatma', 'Kara', '555444', 'fatma@mail.com', 0),
('Zeynep', 'Çelik', '555555', 'zeynep@mail.com', 0),
('Mustafa', 'Öztürk', '555666', 'mustafa@mail.com', 0),
('Emre', 'Aydın', '555777', 'emre@mail.com', 15.00),
('Selin', 'Koç', '555888', 'selin@mail.com', 0),
('Burak', 'Arslan', '555999', 'burak@mail.com', 0),
('Elif', 'Polat', '555000', 'elif@mail.com', 5.00),
('Can', 'Yıldız', '555123', 'can@mail.com', 0),
('Hakan', 'Şahin', '555234', 'hakan@mail.com', 0),
('Esra', 'Kurt', '555345', 'esra@mail.com', 0),
('Cem', 'Uslu', '555456', 'cem@mail.com', 100.00),
('Gamze', 'Tan', '555567', 'gamze@mail.com', 0),
('Deniz', 'Aksoy', '555678', 'deniz@mail.com', 0),
('Umut', 'Kaya', '555789', 'umut@mail.com', 0),
('Pınar', 'Er', '555890', 'pinar@mail.com', 0),
('Serkan', 'Dağ', '555901', 'serkan@mail.com', 0),
('Oğuz', 'Bal', '555012', 'oguz@mail.com', 0);

SET FOREIGN_KEY_CHECKS = 1;
SET SQL_SAFE_UPDATES = 1;