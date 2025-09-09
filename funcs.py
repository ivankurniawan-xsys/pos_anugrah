from models import *
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from sqlalchemy import func

def set_password(password: str, mode: int) -> str:
    kode1 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    kode2 = "NXzY9uOvZwV8xWybD2cJ4hAiBL0a1ErPs6t7UnQoTp5qSgjGCkHlmIReG3fMdK"

    result = ""
    for char in password:
        if mode == 1:  # encrypt
            if char in kode2:
                index = kode2.index(char)
                result += kode1[index]
            else:
                result += char
        elif mode == 2:  # decrypt
            if char in kode1:
                index = kode1.index(char)
                result += kode2[index]
            else:
                result += char
    return result

def format_faktur(cFaktur=None, cInitial="PJL", cTable=HDJual, cModul=None, cModul1=None):
    """
    Generate nomor faktur otomatis mirip VFP FormatFaktur().    
    cFaktur : faktur inputan (bisa None, angka, atau string lengkap)
    cInitial: prefix faktur, contoh "PJL"
    cTable  : model SQLAlchemy (HDJual)
    cModul  : modul filter (opsional)
    """

    now = datetime.now()
    cYear = now.strftime("%y")   # 2 digit tahun
    cMonth = now.strftime("%m")  # 2 digit bulan

    # 1. Jika sudah ada faktur panjang (format lengkap), langsung return
    if cFaktur and len(cFaktur.strip()) == 12:
        return cFaktur

    # 2. Jika user isi angka saja (misal "123"), buat format dengan angka itu
    if cFaktur and cFaktur.strip().isdigit():
        return f"{cInitial}-{cYear}{cMonth}{int(cFaktur):04d}"

    # 3. Auto-generate dari database
    prefix = f"{cInitial}-{cYear}{cMonth}"

    # cari faktur terakhir bulan ini
    query = db.session.query(func.max(cTable.faktur)).filter(
        cTable.faktur.like(f"{prefix}%"))

    # kalau pakai modul → tambahkan filter
    if cModul:
        query = query.filter(cTable.modul == cModul)
    if cModul1:
        query = query.filter(cTable.modul == cModul1)

    last_faktur = query.scalar()

    if last_faktur:
        last_number = int(last_faktur[-4:]) + 1
    else:
        last_number = 1

    return f"{prefix}{last_number:04d}"

def simpan_penjualan(data_header, data_detail, data_bayar, edit=False):
    """
    data_header: dict {faktur, tgl, supcus, gudang, salesman, persen_dis, keterangan, user, ...}
    data_detail: list of dict [{kode, keterangan, qty, harga, jumlah}, ...]
    edit: bool → apakah update atau insert baru
    """

    try:
        if edit:
            # cari header existing
            header = HDJual.query.filter_by(faktur=data_header["faktur"]).first()
            if not header:
                return False, "Faktur tidak ditemukan"

            skip_fields = {"subtotal", "discount", "total", "tunai", "hutang", "lunas", "sisa"}
            for k, v in data_header.items():
                if k not in skip_fields:
                    setattr(header, k, v)

            # hapus detail lama
            header.details.clear()

            # hapus pembayaran lama
            bayar = Bayar.query.filter_by(faktur=data_header["faktur"]).first()
            if bayar:
                db.session.delete(bayar)

        else:
            header = HDJual(**data_header)
            db.session.add(header)

        # tambah detail baru
        for d in data_detail:
            detail = DTJual(**d)
            db.session.add(detail)

        # tambah pembayaran
        if header.status == 1:
            bayar = Bayar(**data_bayar)
            db.session.add(bayar)        

        db.session.commit()
        return True, header.faktur

    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)

def format_indo(value):
    if value is None:
        return ""
    # pastikan float
    value = float(value)
    # cek apakah ada desimal
    if value.is_integer():
        return f"{int(value):,}".replace(",", ".")
    else:
        # format dengan koma sebagai desimal
        return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def get_harga_for_customer(stock, customer_type, qty):
    """
    Hitung harga berdasarkan customer type dan qty.
    """
    # Kalau customer punya type → ambil dari StkHarga
    if customer_type:
        stkharga = StkHarga.query.filter_by(
            kode=stock.kode,
            type_=customer_type,
            aktif=True
        ).first()
        if stkharga:
            return float(stkharga.hargajual)

    # Kalau tidak ada type → pakai harga bertingkat
    if stock.jual3 and qty >= stock.jual3:
        return float(stock.hargajual3 or stock.hargajual)
    elif stock.jual2 and qty >= stock.jual2:
        return float(stock.hargajual2 or stock.hargajual)
    elif stock.jual1 and qty >= stock.jual1:
        return float(stock.hargajual1 or stock.hargajual)
    else:
        return float(stock.hargajual or 0)
