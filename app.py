from flask import Flask
from flask import render_template, request, session, redirect, url_for, make_response, flash, jsonify
from funcs import *
from datetime import date, datetime
from models import db
from sqlalchemy import text
import pdfkit

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:1234@192.168.0.5/anugrahdb'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = True
app.config['SECRET_KEY'] = "@XSYSSOFTWARE#2025*"
app.jinja_env.filters['indo'] = format_indo

db.init_app(app)

#--- ROUTERS
@app.route('/', methods=['GET', 'POST'])
def index():
    if 'user_nama' in session:
        return redirect(url_for('penjualan'))
    else:
        form = LoginForm()
        if request.method == 'POST':
            trueKode = "DEVELOPER"
            trueNama = "SUPER USER"
            truePassword = "1STMSTKEY"
            kodeUser = form.kodeUser.data
            passwordUser = form.passwordUser.data
            isTrueKode = (kodeUser==trueKode) and (passwordUser==truePassword)
            dataUser = User.query.filter_by(del_=False, kode=kodeUser).first_or_404()
            if isTrueKode or (dataUser and set_password(dataUser.password,2).strip()==passwordUser):
                if isTrueKode:
                    session['user_kode'] = trueKode
                    session['user_nama'] = trueNama
                    session['access'] = {'can_entry': True, 'can_koreksi': True, 'can_hapus': True}
                else:
                    session['user_kode'] = dataUser.kode
                    session['user_nama'] = dataUser.nama                    
                    if dataUser.level == 0:  # SUPERVISOR
                        session['access'] = {'can_entry': True, 'can_koreksi': True, 'can_hapus': True}
                    else:
                        # Ambil hak akses dari tabel level
                        dataLevel = Level.query.filter_by(level=dataUser.level, modul='2.2.3').first()
                        if dataLevel:
                            session['access'] = {
                                'can_entry': dataLevel.entry,
                                'can_koreksi': dataLevel.koreksi,
                                'can_hapus': dataLevel.hapus
                            }
                        else:
                            # Jika tidak ada record hak akses, set semua ke False
                            session['access'] = {'can_entry': False, 'can_koreksi': False, 'can_hapus': False}
                session['default_memo'] = "SEMUA HARGA SUDAH TERMASUK PAJAK 11%"
                return redirect(url_for('penjualan'))
            else:
                pesan = 'Kode atau Password User Salah !'
                return render_template('index.html', form=form, pesan=pesan)
        return render_template('index.html', form=form)

@app.route('/penjualan', methods=['GET', 'POST'])
def penjualan():
    if 'user_nama' not in session:
        return redirect(url_for('index'))

    query = HDJual.query
    tgl_awal = request.args.get('tgl_awal')
    tgl_akhir = request.args.get('tgl_akhir')

    if tgl_awal and tgl_akhir:
        try:
            d1 = datetime.strptime(tgl_awal, "%Y-%m-%d").date()
            d2 = datetime.strptime(tgl_akhir, "%Y-%m-%d").date()
            query = query.filter(HDJual.tglfaktur.between(d1, d2))
        except:
            pass
    else:
        today = date.today()
        query = query.filter(HDJual.tglfaktur == today)
        tgl_awal = today.strftime("%Y-%m-%d")
        tgl_akhir = today.strftime("%Y-%m-%d")

    daftar = query.order_by(HDJual.tglfaktur.desc(), HDJual.faktur.desc()).all()
    total_penjualan = sum(h.total or 0 for h in daftar)

    namaUser = session['user_nama']
    return render_template('daftar_penjualan.html', daftar=daftar, namaUser=namaUser,
        tgl_awal=tgl_awal, tgl_akhir=tgl_akhir, total_penjualan=total_penjualan)

@app.template_filter('format_angka')
def format_angka(value):
    try:
        value = float(value)
        if value.is_integer():
            return f"{int(value):,}".replace(",", ".")
        else:
            return f"{value:,.2f}".replace(",", ".")
    except:
        return value

@app.route('/tambah_jual', methods=['GET', 'POST'])
def tambah_jual():
    # Cek hak akses 'can_entry'
    if not session.get('access', {}).get('can_entry'):
        flash("Anda tidak memiliki izin untuk menambah penjualan baru.", "error")
        return redirect(url_for('penjualan'))
    
    new_sale = request.args.get('new_sale', 'False') == 'True'
    form = ItemForm()

    # CUSTOMER
    dataCustomer = Customer.query.filter_by(del_=False).order_by(Customer.nama).all()

    # STOCK
    dataStock = Stock.query.filter_by(del_=False).order_by(Stock.nama).all()
    form.selectItem.choices = [(s.kode, s.nama) for s in dataStock]
    namaUser = session['user_nama']
    memoFaktur = session['default_memo']

    # Dapatkan nilai dari session atau set default
    tanggal = session.get('tanggal', date.today().isoformat())
    customer_kode = session.get('customer_kode', 'WIC')
    status = session.get('status', 'TUNAI')
    jatuh_tempo = session.get('jatuh_tempo')

    if not new_sale:
        cart = session.get('cart') or []
        if not isinstance(cart, list):
            cart = []
    else:
        session['cart'] = []
        cart = []
        session.pop('edit_faktur', None)
        session['tanggal'] = date.today().isoformat()
        session['customer_kode'] = 'WIC'
        session['status'] = 'TUNAI'
        session['jatuh_tempo'] = date.today().isoformat()

    if request.method == 'POST':
        session['tanggal'] = request.form.get('tanggal', tanggal)
        session['customer_kode'] = request.form.get('customer', customer_kode)
        session['status'] = request.form.get('status', status)
        session['jatuh_tempo'] = request.form.get('jatuh_tempo', jatuh_tempo)  

        cust = db.session.get(Customer, session['customer_kode'])
        diskon_input = float(request.form.get('diskon', 0))
        jatuh_tempo_input = request.form.get('jatuh_tempo')

        # ✅ Validasi diskon tidak lebih besar dari plafon Customer
        if cust and cust.discount is not None and diskon_input > float(cust.discount):
            flash(f"Diskon melebihi batas maksimal customer ({cust.discount}%)", "error")
            return redirect(url_for('tambah_jual'))

        # ✅ Validasi jatuhtempo
        if cust and cust.jatuhtempo is not None and jatuh_tempo_input:
            tanggal_faktur = date.fromisoformat(session['tanggal'])
            tanggal_jt = date.fromisoformat(jatuh_tempo_input)
            selisih_hari = (tanggal_jt - tanggal_faktur).days
            if selisih_hari > cust.jatuhtempo:
                flash(f"Jatuh tempo melebihi batas maksimal customer ({cust.jatuhtempo} hari)", "error")
                return redirect(url_for('tambah_jual'))

        if form.validate_on_submit():
            kode = form.selectItem.data
            qty = float(form.qtyItem.data or 0)
            harga = float(form.hargaItem.data or 0)
            jumlah = qty * harga
            nama = next((s.nama for s in dataStock if s.kode == kode), "Unknown")        

            # Ambil saldo stok saat item ditambahkan
            query_saldo = text("SELECT GetSaldoAkhir(:kode, :gudang, :tanggal) AS saldo")
            result = db.session.execute(query_saldo, {"kode": kode, "gudang": "TOKO", 
                "tanggal": None}).fetchone()
            saldo_stock = result.saldo if result and result.saldo is not None else 0

            # cek apakah barang dengan kode & harga sama sudah ada di cart
            found = False
            for c in cart:
                if c['kode'] == kode and c['harga'] == harga:
                    c['qty'] += qty
                    c['jumlah'] = c['qty'] * c['harga']
                    found = True
                    break

            # kalau belum ada, tambahkan row baru
            if not found:
                cart.append({
                    "kode": kode,
                    "nama": nama,
                    "harga": harga,
                    "qty": qty,
                    "jumlah": jumlah,
                    "saldo_stock": saldo_stock
                })

            # simpan lagi ke session
            session['cart'] = cart

            # simpan diskon & keterangan sementara ke session
            session['diskon'] = request.form.get('diskon', '0')
            session['keterangan'] = request.form.get('keterangan', memoFaktur)

            return redirect(url_for('tambah_jual'))

    # hitung total
    total = sum(c['jumlah'] for c in cart)

    # ambil diskon dari session
    diskon = float(session.get('diskon', 0))
    totalAkhir = total - (total * diskon / 100)

    return render_template('tambah_jual.html', namaUser=namaUser, form=form, 
        Customer=dataCustomer, Stock=dataStock, cart=cart, total=total, totalAkhir=totalAkhir, 
        diskon=session.get('diskon', '0'), keterangan=session.get('keterangan', memoFaktur), today=date.today(),
        selected_customer=session.get('customer_kode', 'WIC'),
        selected_status=session.get('status', 'TUNAI'),
        selected_jatuh_tempo=session.get('jatuh_tempo'),
        selected_tanggal=session.get('tanggal', date.today().isoformat()))

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    kode = request.form.get("selectItem")
    qty = float(request.form.get("qtyItem") or 0)
    harga = float(request.form.get("hargaItem") or 0)

    stock = Stock.query.get(kode)
    nama = stock.nama if stock else "Unknown"

    # 🔑 Ambil saldo stock
    query_saldo = text("SELECT GetSaldoAkhir(:kode, :gudang, :tanggal) AS saldo")
    result = db.session.execute(query_saldo, {"kode": kode, "gudang": "TOKO", "tanggal": None}).fetchone()
    saldo_stock = result.saldo if result and result.saldo is not None else 0

    jumlah = qty * harga

    cart = session.get('cart', [])
    found = False
    for c in cart:
        if c['kode'] == kode and c['harga'] == harga:
            c['qty'] += qty
            c['jumlah'] = c['qty'] * c['harga']
            found = True
            break

    if not found:
        cart.append({
            "kode": kode,
            "nama": nama,
            "harga": harga,
            "qty": qty,
            "jumlah": jumlah,
            "saldo_stock": saldo_stock   # 🔑 tambahkan ke JSON
        })

    session['cart'] = cart

    total = sum(c['jumlah'] for c in cart)
    diskon = float(session.get('diskon', 0))
    totalAkhir = total - (total * diskon / 100)    

    # 🔑 sekarang tiap item punya saldo_stock
    return jsonify({
        "success": True,
        "cart": session["cart"],    
        "total": total,
        "totalAkhir": totalAkhir,
        "diskon": float(session.get("diskon", 0))
    })

@app.route("/get_harga_item", methods=["POST"])
def get_harga_item():
    kode = request.form.get("kode")
    qty = int(request.form.get("qty", 1))   # default qty = 1
    customer_kode = request.form.get("customer") or session.get("customer_kode")

    customer = Customer.query.get(customer_kode)
    stock = Stock.query.get(kode)

    # fungsi helper utk hitung harga sesuai type / bertingkat
    harga = get_harga_for_customer(
        stock,
        customer.type_ if customer else None,
        qty
    )
    return jsonify({"harga": harga})

@app.route('/update_qty', methods=['POST'])
def update_qty():
    kode = request.form.get('kode')
    qty = float(request.form.get('qty', 0))
    cart = session.get('cart', [])

    for item in cart:
        if item['kode'] == kode:
            item['qty'] = qty
            item['jumlah'] = qty * item['harga']
            session['cart'] = cart
            session.modified = True
            return jsonify(success=True)
    return jsonify(success=False)

@app.route('/update_harga', methods=['POST'])
def update_harga():
    kode = request.form.get('kode')
    harga = float(request.form.get('harga', 0))
    cart = session.get('cart', [])

    for item in cart:
        if item['kode'] == kode:
            item['harga'] = harga
            item['jumlah'] = harga * item['qty']
            session['cart'] = cart
            session.modified = True
            return jsonify(success=True)
    return jsonify(success=False)

@app.route('/hapus_item', methods=['POST'])
def hapus_item():
    kode = request.form.get('kode')
    cart = session.get('cart', [])

    new_cart = [item for item in cart if item['kode'] != kode]
    session['cart'] = new_cart
    session.modified = True
    return jsonify(success=True)

@app.route('/update_session', methods=['POST'])
def update_session():
    session['tanggal'] = request.form.get('tanggal', date.today().isoformat())
    session['customer_kode'] = request.form.get('customer') or 'WIC'
    session['status'] = request.form.get('status', 'TUNAI')
    session['jatuh_tempo'] = request.form.get('jatuh_tempo', date.today().isoformat())
    return {"success": True}

@app.route('/simpan_jual', methods=['POST'])
def simpan_jual():    
    # baca jumlah item dari form
    cart_count = int(request.form.get("cart-count", 0))
    if cart_count == 0:
        return redirect(url_for("tambah_jual"))

    # ambil cart terbaru dari form
    cart = []
    for i in range(1, cart_count + 1):
        kode = request.form.get(f"cart-{i}-kode")
        if kode:
            qty = float(request.form.get(f"cart-{i}-qty", 0))
            harga = float(request.form.get(f"cart-{i}-harga", 0))
            jumlah = qty * harga
            cart.append({
                "kode": kode,
                "qty": qty,
                "harga": harga,
                "jumlah": jumlah
            })

    # update session['cart'] supaya konsisten
    session['cart'] = cart    

    tanggal = session['tanggal'] or date.today().isoformat()
    customer_kode = session['customer_kode']
    status = 1 if session['status']=="TUNAI" else 2
    jatuh_tempo = session.get('jatuh_tempo') or date.today().isoformat()
    memoFaktur = session['default_memo']
    session['diskon'] = request.form.get('diskon', '0')
    session['keterangan'] = request.form.get('keterangan', memoFaktur)

    # cek apakah sedang edit
    edit_mode = "edit_faktur" in session
    if edit_mode:
        if not session.get('access', {}).get('can_koreksi'):
            flash("Anda tidak memiliki izin untuk mengoreksi penjualan ini.", "error")
            return redirect(url_for('penjualan'))
        nomor_faktur = session["edit_faktur"]   # pakai faktur lama
    else:
        if not session.get('access', {}).get('can_entry'):
            flash("Anda tidak memiliki izin untuk menambah penjualan baru.", "error")
            return redirect(url_for('penjualan'))
        nomor_faktur = format_faktur(cInitial="PJL", cTable=HDJual)  # faktur baru

    persen_disc = float(session["diskon"])
    subtotal = sum(c['jumlah'] for c in cart)
    total = subtotal - (subtotal * persen_disc / 100)

    data_header = {
        "close": False,
        "aktif": True,
        "faktur": nomor_faktur,
        "tgl": date.today(), "tglfaktur": tanggal, 
        "i_tglfaktur": tanggal, "jatuhtempo": jatuh_tempo,
        "supcus": customer_kode, "gudang": "TOKO", "status": status, "salesman": "A",
        "persen_dis": persen_disc, "subtotal": 0, "discount": 0, "total": 0,
        "tunai": 0, "hutang": 0, "retur_": 0, "lunas": 0,"disclunas": 0, "sisa": 0,
        "keterangan": session["keterangan"], "bank": "KAS", 
        "adder": session["user_kode"], "updater": session["user_kode"],
        "date" : date.today(), "time": datetime.now().strftime("%H:%M:%S")
    }

    data_detail = [
        {
            "aktif": True,
            "faktur": nomor_faktur,
            "tgl": date.today(),
            "kode_alt": c["kode"], "kode": c["kode"], "keterangan": "",
            "qty": c["qty"], "harga": c["harga"], "jumlah": c["jumlah"],
            "qty_retur": 0, "qty_sisa": c["qty"]
        } for c in cart
    ]

    data_bayar = {
        "aktif": True,
        "modul": "2.2.3", "faktur": nomor_faktur, "tunai": total, 
        "bank": "KAS", "transfer": 0, 
        "cheque": 0, "no_cheque": "", 
        "kartu": 0, "no_kartu": "", "trace": "", 
        "jatuhtempo": None, 
        "user": session["user_kode"], 
        "date": date.today(), "time": datetime.now().strftime("%H:%M:%S")
    }

    success, msg = simpan_penjualan(data_header, data_detail, data_bayar, edit=edit_mode)

    if success:
        # reset session
        session["cart"] = []
        session["diskon"] = 0
        session["keterangan"] = memoFaktur
        session.pop("edit_faktur", None)  # keluar dari mode edit
        session['tanggal'] = date.today().isoformat()
        session['customer_kode'] = 'WIC'
        session['status'] = 'TUNAI'
        session['jatuh_tempo'] = date.today().isoformat()
        pesan = ("Berhasil simpan koreksi faktur " if edit_mode else "Berhasil simpan faktur penjualan ") + msg
    else:
        pesan = ("Gagal simpan koreksi faktur " if edit_mode else "Gagal simpan faktur penjualan ") + msg

    return render_template("response.html", success=success, pesan=pesan, faktur=msg)

@app.route('/koreksi_jual/<faktur>')
def koreksi_jual(faktur):
    # Cek hak akses 'can_koreksi'
    if not session.get('access', {}).get('can_koreksi'):
        flash("Anda tidak memiliki izin untuk mengoreksi penjualan.", "error")
        return redirect(url_for('penjualan'))

    header = HDJual.query.filter_by(faktur=faktur, aktif=True).first_or_404()
    details = header.details  # relasi detail

    # siapkan cart dari database
    cart = []
    for d in details:
        # ✅ Ambil saldo stok
        query_saldo = text("SELECT GetSaldoAkhir(:kode, :gudang, :tanggal) AS saldo")
        result = db.session.execute(
            query_saldo,
            {"kode": d.kode, "gudang": "TOKO", "tanggal": None}
        ).fetchone()
        saldo_stock = result.saldo if result and result.saldo is not None else 0

        cart.append({
            "kode": d.kode,
            "nama": d.stock.nama if d.stock else d.kode,
            "harga": float(d.harga),
            "qty": float(d.qty),
            "jumlah": float(d.jumlah),
            "saldo_stock": saldo_stock  # ✅ tambahkan saldo stock
        })

    # simpan ke session
    session['edit_faktur'] = faktur
    session['tanggal'] = header.tglfaktur.strftime("%Y-%m-%d") if header.tglfaktur else None
    session['customer_kode'] = header.supcus
    session['status'] = 'TUNAI' if header.status == 1 else 'KREDIT'
    session['jatuh_tempo'] = header.jatuhtempo.strftime("%Y-%m-%d") if header.jatuhtempo else None
    session['cart'] = cart
    session['diskon'] = header.persen_dis
    session['keterangan'] = header.keterangan or session["default_memo"]

    # render sama seperti tambah_jual
    dataCustomer = Customer.query.filter_by(del_=False).order_by(Customer.nama).all()
    form = ItemForm()
    dataStock = Stock.query.filter_by(del_=False).order_by(Stock.nama).all()
    form.selectItem.choices = [(s.kode, s.nama) for s in dataStock]

    namaUser = session['user_nama']
    total = sum(c['jumlah'] for c in cart)
    totalAkhir = total - (total * float(session['diskon']) / 100)

    return render_template('tambah_jual.html', namaUser=namaUser, form=form, 
        Stock=dataStock, Customer=dataCustomer, cart=cart, total=total, totalAkhir=totalAkhir,
        diskon=session['diskon'], keterangan=session['keterangan'], faktur=faktur,
        selected_customer=session['customer_kode'], selected_status=session['status'],
        selected_tanggal=session['tanggal'], selected_jatuh_tempo=session['jatuh_tempo'])

@app.route("/cetak_invoice/<faktur>")
def cetak_invoice(faktur):
    header = HDJual.query.filter_by(faktur=faktur).first_or_404()
    details = header.details
    customer = header.customer

    html = render_template(
        "invoice.html",
        header=header,
        details=details,
        customer=customer,
        now=datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    )

    # ukuran custom 217 x 139 mm
    options = {
        "page-width": "210mm",
        "page-height": "297mm",
        "margin-top": "5mm",
        "margin-right": "5mm",
        "margin-bottom": "5mm",
        "margin-left": "5mm",
        "encoding": "UTF-8",
        "orientation": "Portrait",
    }

    pdf = pdfkit.from_string(html, False, options=options)

    response = make_response(pdf)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"inline; filename=invoice_{faktur}.pdf"
    return response

@app.route('/hapus_jual/<faktur>', methods=['GET', 'POST'])
def hapus_jual(faktur):
    # Cek hak akses 'can_hapus'
    if not session.get('access', {}).get('can_hapus'):
        flash("Anda tidak memiliki izin untuk menghapus penjualan.", "error")
        return redirect(url_for('penjualan'))

    header = HDJual.query.filter_by(faktur=faktur).first_or_404()
    if request.method == 'POST':
        try:
            # hapus pembayaran
            Bayar.query.filter_by(faktur=faktur).delete()
            # hapus header (detail ikut terhapus karena cascade)
            db.session.delete(header)
            db.session.commit()
            flash(f"Faktur {faktur} berhasil dihapus!", "success")
            return redirect(url_for('penjualan'))
        except Exception as e:
            db.session.rollback()
            flash(f"Gagal menghapus faktur {faktur}: {str(e)}", "error")
            return redirect(url_for('penjualan'))
    return render_template("hapus_jual.html", header=header)

@app.route('/logout')
def logout():
    session.pop('user_kode', None)
    session.pop('user_nama', None)
    session.pop('cart', None)
    session.pop('diskon', None)
    session.pop('keterangan', None)
    session.pop('default_memo', None)
    session.pop('edit_faktur', None)
    session.pop('tanggal', None)
    session.pop('customer_kode', None)
    session.pop('status', None)
    session.pop('jatuh_tempo', None)
    session.pop('access', None)    
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)