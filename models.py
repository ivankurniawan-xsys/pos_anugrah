from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, DecimalField, DateField
from wtforms.validators import DataRequired, Length, Optional

db = SQLAlchemy()

#--- TABLES
class User(db.Model):
    __tablename__ = 'user'
    del_ = db.Column("del",db.Boolean, default=False)
    kode = db.Column(db.String(10), primary_key=True, nullable=False)
    nama = db.Column(db.String(30))
    password = db.Column(db.String(10))
    level = db.Column(db.Integer)
    keterangan = db.Column(db.String(50))
    foto = db.Column(db.String(250))

class Level(db.Model):
    __tablename__ = 'level'
    level = db.Column(db.Integer, primary_key=True, nullable=False)
    modul = db.Column(db.String(10), primary_key=True, nullable=False)
    akses = db.Column(db.Boolean)
    entry = db.Column(db.Boolean)
    koreksi = db.Column(db.Boolean)
    hapus = db.Column(db.Boolean)

class Stock(db.Model):
    __tablename__ = 'stock'
    del_ = db.Column("del",db.Boolean, default=False)
    kode = db.Column(db.String(50), primary_key=True, nullable=False)
    nama = db.Column(db.String(100))
    hargajual = db.Column(db.Numeric(12,2))
    hargajual1 = db.Column(db.Numeric(12, 2))
    hargajual2 = db.Column(db.Numeric(12, 2))
    hargajual3 = db.Column(db.Numeric(12, 2))
    jual = db.Column(db.Integer)
    jual1 = db.Column(db.Integer)
    jual2 = db.Column(db.Integer)
    jual3 = db.Column(db.Integer)

    # Relasi one-to-many ke StkHarga
    # Bisa diakses melalui `stock.stkharga_entries`
    stkharga_entries = db.relationship('StkHarga', backref='stock_data', lazy=True, cascade='all, delete-orphan')

class StkHarga(db.Model):
    __tablename__ = 'stkharga'
    aktif = db.Column(db.Boolean, default=True)
    kode = db.Column(db.String(50), db.ForeignKey('stock.kode'), primary_key=True)
    type_ = db.Column("type", db.String(10), db.ForeignKey('type.kode'), primary_key=True)
    hargajual = db.Column(db.Numeric(12, 2))

class Type(db.Model):
    __tablename__ = 'type'    
    del_ = db.Column('del', db.Boolean, default=False)
    kode = db.Column(db.String(10), primary_key=True)
    keterangan = db.Column(db.String(50))
    
    # Hubungan balik ke StkHarga (bisa diakses melalui `type.stkharga_entries`)
    stkharga_entries = db.relationship('StkHarga', backref='type_data', lazy=True)

    # Hubungan balik ke Customer
    customers = db.relationship("Customer", back_populates="type_data")    

class Customer(db.Model):
    __tablename__ = "customer"
    del_ = db.Column("del", db.Boolean)
    kode = db.Column(db.String(10), primary_key=True)
    nama = db.Column(db.String(30))
    alamat = db.Column(db.String(40))
    kota = db.Column(db.String(20))
    type_ = db.Column("type", db.String(10), db.ForeignKey('type.kode'))
    telepon = db.Column(db.String(21))
    handphone = db.Column(db.String(21))
    jatuhtempo = db.Column(db.Integer)
    discount = db.Column(db.Numeric(6, 2))
    akhir = db.Column(db.Numeric(15, 2))
    plafon = db.Column(db.Numeric(15, 2))

    # Relasi many-to-one ke Type
    type_data = db.relationship("Type", back_populates="customers")

    # Relasi ke HDJual (satu customer bisa punya banyak penjualan)
    penjualans = db.relationship("HDJual", back_populates="customer")

class DTJual(db.Model):
    __tablename__ = "dtjual"
    aktif = db.Column(db.Boolean)
    faktur = db.Column(db.String(12), db.ForeignKey("hdjual.faktur"), primary_key=True, nullable=False)
    tgl = db.Column(db.Date)
    kode_alt = db.Column(db.String(50))
    kode = db.Column(db.String(50), db.ForeignKey("stock.kode"), primary_key=True, nullable=True)
    keterangan = db.Column(db.String(100))
    qty = db.Column(db.Numeric(10, 2))
    harga = db.Column(db.Numeric(12, 2), primary_key=True, nullable=False)
    jumlah = db.Column(db.Numeric(12, 2))
    qty_retur = db.Column(db.Numeric(10, 2))
    qty_sisa = db.Column(db.Numeric(10, 2))

    # Relasi ke header (HDJual)
    header = db.relationship("HDJual", back_populates="details")

    # Relasi opsional ke stock
    stock = db.relationship("Stock", backref="penjualans", lazy=True)

class HDJual(db.Model):
    __tablename__ = "hdjual"
    close = db.Column(db.Boolean)
    aktif = db.Column(db.Boolean)
    faktur = db.Column(db.String(12), primary_key=True)
    tgl = db.Column(db.Date)
    tglfaktur = db.Column(db.Date)
    i_tglfaktur = db.Column(db.Date)
    jatuhtempo = db.Column(db.Date)
    supcus = db.Column(db.String(10), db.ForeignKey("customer.kode"))
    gudang = db.Column(db.String(10))
    i_gudang = db.Column(db.String(10))
    salesman = db.Column(db.String(10))
    status = db.Column(db.Integer)
    persen_dis  = db.Column(db.Numeric(6, 2))
    subtotal = db.Column(db.Numeric(12, 2))
    discount = db.Column(db.Numeric(12, 2))
    total = db.Column(db.Numeric(12, 2))
    tunai = db.Column(db.Numeric(12, 2))
    hutang = db.Column(db.Numeric(12, 2))
    retur_ = db.Column(db.Numeric(12, 2))
    lunas = db.Column(db.Numeric(12, 2))
    disclunas = db.Column(db.Numeric(12, 2))
    sisa = db.Column(db.Numeric(12, 2))
    keterangan = db.Column(db.String(100))
    bank = db.Column(db.String(10))
    adder = db.Column(db.String(10))
    updater = db.Column(db.String(10))
    eraser = db.Column(db.String(10))
    date = db.Column(db.Date)
    time = db.Column(db.String(8))

    # Relasi ke customer
    customer = db.relationship("Customer", back_populates="penjualans")

    # Relasi ke detail (DTJual)
    details = db.relationship("DTJual", back_populates="header", cascade="all, delete-orphan")

class Bayar(db.Model):
    __tablename__ = "bayar"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    aktif = db.Column(db.Boolean, default=True)
    modul = db.Column(db.String(10))
    faktur = db.Column(db.String(12), db.ForeignKey("hdjual.faktur"))
    tunai = db.Column(db.Numeric(12, 2), default=0)
    kartu = db.Column(db.String(10))
    no_kartu = db.Column(db.String(25))
    trace = db.Column(db.String(10))
    total = db.Column(db.Numeric(12, 2), default=0)
    transfer = db.Column(db.Numeric(12, 2), default=0)
    bank = db.Column(db.String(10))
    cheque = db.Column(db.Numeric(12, 2), default=0)
    no_cheque = db.Column(db.String(20))
    jatuhtempo = db.Column(db.Date)
    user = db.Column(db.String(10))
    date = db.Column(db.Date)
    time = db.Column(db.String(8))

#--- FORMS
class LoginForm(FlaskForm):
    kodeUser = StringField('Kode ', validators=[DataRequired(), Length(max= 10)])
    passwordUser = PasswordField('Password ', validators=[DataRequired(), Length(max= 10)])
    submitUser = SubmitField('🔑 Login')

class ItemForm(FlaskForm):
    filterItem = StringField('Cari Barang')
    selectItem = SelectField('Daftar Barang', validators=[DataRequired()])
    hargaItem = DecimalField('Harga', validators=[DataRequired()])
    qtyItem = DecimalField('Qty', validators=[DataRequired()])
    addItem = SubmitField('Tambah')