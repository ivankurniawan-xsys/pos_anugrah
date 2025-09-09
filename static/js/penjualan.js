function formatAngka(num){
    let n = Number(num);
    return Number.isInteger(n) ? n.toLocaleString("id-ID") : n.toLocaleString("id-ID",{minimumFractionDigits:2});
}

function fetchHarga(kode, qty, customerKode, callback) {
    return fetch("/get_harga_item", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: `kode=${encodeURIComponent(kode)}&qty=${qty}&customer=${encodeURIComponent(customerKode)}`
    })
    .then(r => r.json())
    .then(data => {
        if (callback) callback(data.harga);
        return data; // supaya bisa tetap pakai .then()
    });
}

function setHarga(harga) {
    hargaField.value = harga;
    hargaDisplay.innerText = "Rp " + formatAngka(harga);
    qtyField.value = 1;
    updateSubtotal();
}

// --- FILTER CUSTOMER ---
const filterCustomerInput = document.getElementById("filterCustomer");
const customerSelect = document.getElementById("customer");

// Simpan semua opsi customer
const allCustomerOptions = Array.from(customerSelect.options);

// Filter customer berdasarkan ketikan
filterCustomerInput.addEventListener("keyup", function() {
    const filterText = filterCustomerInput.value.trim();
    const escaped = filterText.replace(/[-\/\\^$+?.()|[\]{}]/g, "\\$&");
    const regexStr = escaped.replace(/\*/g, ".*");
    const regex = new RegExp(regexStr, "i");

    customerSelect.innerHTML = "";
    allCustomerOptions.forEach(opt => {
        if (regex.test(opt.text)) {
            customerSelect.appendChild(opt);
        }
    });

    if (customerSelect.options.length > 0) {
        customerSelect.selectedIndex = 0;
    
        const qty = parseFloat(qtyField.value) || 1;
        const customerKode = customerSelect.value;
        const stockKode = itemSelect.value;
    
        if (stockKode) {
            fetchHarga(stockKode, qty, customerKode, function(harga) {
                setHarga(harga || 0);
            });
        }
    }
});

// Status - kontrol jatuh tempo
const statusSelect = document.getElementById("status");
const tanggalInput = document.getElementById("tanggal");
const jatuhTempoInput = document.getElementById("jatuh_tempo");

function toggleJatuhTempo() {
    if (statusSelect.value === "TUNAI") {
        jatuhTempoInput.value = "";
        jatuhTempoInput.disabled = true;
        jatuhTempoInput.required = false;
    } else {
        // default KREDIT = hari ini
        const today = new Date().toISOString().split("T")[0];
        if (!jatuhTempoInput.value) {
            jatuhTempoInput.value = today;
        }
        jatuhTempoInput.disabled = false;
        jatuhTempoInput.required = true;
    }
}

statusSelect.addEventListener("change", toggleJatuhTempo);
// jalankan sekali di awal
toggleJatuhTempo();            

jatuhTempoInput.addEventListener("change", function() {
    let selectedOption = customerSelect.options[customerSelect.selectedIndex];
    let maxHari = parseInt(selectedOption.dataset.jatuhtempo || 0);

    let tglFaktur = new Date(tanggalInput.value);
    let tglJT = new Date(jatuhTempoInput.value);

    let selisih = Math.floor((tglJT - tglFaktur) / (1000 * 60 * 60 * 24));

    if (selisih > maxHari) {
        alert(`Jatuh tempo tidak boleh lebih dari ${maxHari} hari untuk customer ini`);
        let tglBaru = new Date(tglFaktur);
        tglBaru.setDate(tglFaktur.getDate() + maxHari);
        jatuhTempoInput.value = tglBaru.toISOString().split("T")[0];
    }
});

// === Sync header form ke session ===
function updateSession() {
    const formData = new URLSearchParams();
    formData.append("tanggal", document.getElementById("tanggal").value);
    formData.append("customer", document.getElementById("customer").value);
    formData.append("status", document.getElementById("status").value);
    formData.append("jatuh_tempo", document.getElementById("jatuh_tempo").value);

    fetch("/update_session", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: formData.toString()
    }).then(r => r.json()).then(res => {
        if (!res.success) {
            console.error("Gagal update session");
        }
    });
}

// pasang listener
document.getElementById("tanggal")?.addEventListener("change", updateSession);
document.getElementById("customer")?.addEventListener("change", updateSession);
document.getElementById("status")?.addEventListener("change", updateSession);
document.getElementById("jatuh_tempo")?.addEventListener("change", updateSession);

const filterItem   = document.getElementById("filterItem");
const itemSelect   = document.getElementById("selectItem");
const hargaField   = document.getElementById("hargaItem");
const qtyField     = document.getElementById("qtyItem");
const hargaDisplay = document.getElementById("hargaFormatted");
const subtotalLbl  = document.getElementById("subtotal");

// simpan semua opsi untuk filter
const allOptions = Array.from(itemSelect.options);

// filter select berdasarkan ketikan
filterItem.addEventListener("keyup", function() {
    let filterText = filterItem.value.trim();
    let escaped = filterText.replace(/[-\/\\^$+?.()|[\]{}]/g, "\\$&");
    let regexStr = escaped.replace(/\*/g, ".*");
    let regex = new RegExp(regexStr, "i");

    itemSelect.innerHTML = "";
    allOptions.forEach(opt => {
        if (regex.test(opt.text)) {
            itemSelect.appendChild(opt);
        }
    });

    if (itemSelect.options.length > 0) {
        itemSelect.selectedIndex = 0;
    
        // ambil qty yg sedang ada (default 1 kalau kosong)
        const qty = parseFloat(qtyField.value) || 1;
        const customerKode = document.getElementById("customer").value;
        const stockKode = itemSelect.value;
    
        fetchHarga(stockKode, qty, customerKode, function(harga) {
            setHarga(harga || 0);
        });
    }   
});

// fungsi untuk update harga, qty, subtotal
function updateHargaQty() {
    if (itemSelect.selectedIndex >= 0) {
        let harga = itemSelect.options[itemSelect.selectedIndex].getAttribute("data-harga");
        hargaField.value = Number(harga);
        hargaDisplay.innerText = "Rp " + formatAngka(harga);
        qtyField.value = 1;
        updateSubtotal();
    }
}

// fungsi update subtotal
function updateSubtotal() {
    let harga = parseFloat(hargaField.value) || 0;
    let qty   = parseFloat(qtyField.value) || 0;
    let sub   = harga * qty;
    subtotalLbl.innerText = "Rp " + formatAngka(sub);
}

// saat user pilih item lain
itemSelect.addEventListener("change", function() {
    let kode = this.value;
    let qty = parseFloat(qtyField.value) || 1;
    let customerKode = document.getElementById("customer").value;

    fetchHarga(kode, qty, customerKode, function(harga) {
        hargaField.value = harga;
        hargaDisplay.innerText = "Rp " + formatAngka(harga);
        updateSubtotal();
    });
});

// saat harga manual diubah
hargaField.addEventListener("input", function() {
    let val = parseFloat(hargaField.value);
    if (!isNaN(val)) {
        hargaDisplay.innerText = "Rp " + formatAngka(val);
    } else {
        hargaDisplay.innerText = "";
    }
    updateSubtotal();
});

// saat qty berubah
qtyField.addEventListener("input", function() {
    let kode = itemSelect.value;
    let qty = parseFloat(this.value) || 1;
    let customerKode = document.getElementById("customer").value;

    fetchHarga(kode, qty, customerKode, function(harga) {
        hargaField.value = harga;
        hargaDisplay.innerText = "Rp " + formatAngka(harga);
        updateSubtotal();
    });
});

// Tambah item via AJAX
const btnAdd = document.getElementById("btnAddItem");
const form = document.querySelector("form");

if (btnAdd) {
    btnAdd.addEventListener("click", function(e) {
        e.preventDefault();
    
        // 1️⃣ Sync semua edit-qty & edit-harga ke server sebelum Add Item
        const rows = document.querySelectorAll("#cartTable tr[data-kode]");
        const syncPromises = Array.from(rows).map(row => {
            const kode = row.dataset.kode;
            const qty = parseFloat(row.querySelector(".edit-qty").value) || 1;
            const harga = parseFloat(row.querySelector(".edit-harga").value) || 0;
    
            // update qty
            const p1 = fetch(window.appUrls.updateQty, {
                method: "POST",
                headers: {"Content-Type":"application/x-www-form-urlencoded"},
                body:`kode=${kode}&qty=${qty}`
            });
    
            // update harga
            const p2 = fetch(window.appUrls.updateHarga, {
                method: "POST",
                headers: {"Content-Type":"application/x-www-form-urlencoded"},
                body:`kode=${kode}&harga=${harga}`
            });
    
            return Promise.all([p1, p2]);
        });
    
        // 2️⃣ Setelah semua sync selesai, baru kirim FormData addToCart
        Promise.all(syncPromises).then(() => {
            let formData = new FormData(form);
            fetch(window.appUrls.addToCart, {
                method: "POST",
                body: formData
            })            
            .then(r => r.json())
            .then(res => {
                if (res.success) {
                    // rebuild tabel cart
                    let tableRows = `
                        <tr>
                            <th style="width:5%;">No</th>
                            <th style="width:45%;">Nama Barang</th>
                            <th style="width:10%; text-align:left;">Qty</th>
                            <th style="width:15%; text-align:left;">Harga</th>
                            <th style="width:15%; text-align:left;">Jumlah</th>
                            <th style="width:5%; text-align:center;">Hapus</th>
                        </tr>
                    `;
    
                    res.cart.forEach((item, i) => {
                        tableRows += `
                        <tr data-kode="${item.kode}">
                            <td class="no-col">${i+1}</td>
                            <td>
                            ${item.nama}
                            ${item.saldo_stock !== undefined && item.saldo_stock !== null 
                                ? `&nbsp;&nbsp;<span class="saldo-info">/${formatAngka(item.saldo_stock)}</span>` 
                                : ""}
                            </td>
                            <td>
                                <input type="number" class="form-control form-control-sm edit-qty" data-kode="${item.kode}" value="${item.qty}" style="width:70px;">
                            </td>
                            <td>
                                <input type="number" class="form-control form-control-sm edit-harga" data-kode="${item.kode}" value="${item.harga}" style="width:90px;">
                            </td>
                            <td>Rp <span class="jumlah-item fw-bold text-success" data-jumlah="${item.jumlah}">${formatAngka(item.jumlah)}</span></td>
                            <td class="text-center">
                                <button type="button" class="btn btn-sm btn-danger hapus-btn" data-kode="${item.kode}" data-no="${i+1}">✖</button>
                            </td>
                            <td style="display:none">
                                <input type="hidden" name="cart-${i+1}-kode" value="${item.kode}">
                                <input type="hidden" name="cart-${i+1}-qty" class="cart-qty" value="${item.qty}">
                                <input type="hidden" name="cart-${i+1}-harga" class="cart-harga" value="${item.harga}">
                            </td>
                        </tr>`;
                    });
    
                    // Tambahkan input hidden cart-count ke dalam string
                    tableRows += `<input type="hidden" name="cart-count" value="${res.cart.length}">`;

                    // footer subtotal, diskon, total
                    tableRows += `
                        <tr>
                            <td colspan="4" style="text-align:right;"><strong>Sub Total</strong></td>
                            <td style="text-align:left;" id="totalSubtotal"><strong>Rp ${formatAngka(res.total)}</strong></td>
                            <td></td>
                        </tr>
                        <tr>
                            <td colspan="4" style="text-align:right;"><strong>Diskon (%)</strong></td>
                            <td style="text-align:left;">
                                <input type="number" id="diskon" name="diskon" value="${res.diskon || 0}" min="0" max="100" step="0.01" style="width:60px;">
                            </td>
                            <td></td>
                        </tr>
                        <tr>
                            <td colspan="4" style="text-align:right;"><strong>Total</strong></td>
                            <td style="text-align:left;"><strong id="totalAkhir">Rp ${formatAngka(res.totalAkhir)}</strong></td>
                            <td></td>
                        </tr>
                    `;
    
                    document.querySelector("#cartTable").innerHTML = tableRows;    

                    // re-attach listener untuk qty, harga, hapus
                    attachCartListeners();
    
                    document.getElementById("simpanWrapper").style.display = res.cart.length > 0 ? "block" : "none";
                } else {
                    alert(res.error || "Gagal menambah item");
                }
            });
        });
    });    
}

// fungsi untuk re-attach event handler setelah rebuild tabel
function attachCartListeners() {
    document.querySelectorAll(".edit-qty").forEach(input => {
        input.addEventListener("change", function() {
            let kode = this.dataset.kode;
            let qty = parseFloat(this.value) || 1;
            let customerKode = document.getElementById("customer").value;
            let row = input.closest("tr");
            // update hidden input
            let hiddenQty = row.querySelector(".cart-qty");
            if(hiddenQty) hiddenQty.value = qty;

            if (!window.appUrls?.updateQty) {
                console.error("updateQty URL belum didefinisikan");
                return;
            }
            fetch(window.appUrls.updateQty, {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: `kode=${kode}&qty=${qty}`
            })
            .then(r => r.json()).then(res => {
                if (res.success) {
                    let harga=parseFloat(row.querySelector(".edit-harga").value)||0;
                    let jumlah=harga*qty;
                    let span=row.querySelector(".jumlah-item");
                    span.dataset.jumlah = jumlah;
                    span.innerText = formatAngka(jumlah);
                    updateTotals();                
                }
            });
        });
    });

    document.querySelectorAll(".edit-harga").forEach(input => {
        input.addEventListener("change", function() {
            let kode = this.dataset.kode;
            let harga = parseFloat(this.value) || 0;
            let row=this.closest("tr");
            // update hidden input
            let hiddenHarga = row.querySelector(".cart-harga");
            if(hiddenHarga) hiddenHarga.value = harga;

            if (!window.appUrls?.updateHarga) {
                console.error("updateHarga URL belum didefinisikan");
                return;
            }            
            fetch(window.appUrls.updateHarga, {
                method:"POST",
                headers:{"Content-Type":"application/x-www-form-urlencoded"},
                body:`kode=${kode}&harga=${harga}`
            })
            .then(r=>r.json()).then(res=>{
                if(res.success){                    
                    let qty=parseFloat(row.querySelector(".edit-qty").value)||0;
                    let jumlah=harga*qty;
                    let span=row.querySelector(".jumlah-item");
                    span.dataset.jumlah=jumlah;
                    span.innerText=formatAngka(jumlah);
                    updateTotals();
                }
            });
        });
    });

    document.querySelectorAll(".hapus-btn").forEach(btn=>{
        btn.addEventListener("click",function(e){
            e.preventDefault();
            let no=this.dataset.no;
            if(!confirm(`Item no ${no} akan dihapus ?`)) return;
            let kode=this.dataset.kode;
            if (!window.appUrls?.hapusItem) {
                console.error("hapusItem URL belum didefinisikan");
                return;
            }            
            fetch(window.appUrls.hapusItem,{
                method:"POST",
                headers:{"Content-Type":"application/x-www-form-urlencoded"},
                body:`kode=${kode}`
            })
            .then(r=>r.json()).then(res=>{
                if(res.success){
                    let row=this.closest("tr");
                    row.remove();
                    document.querySelectorAll(".no-col").forEach((td,i)=>td.innerText=i+1);
                    updateTotals();
           
                    // cek lagi cart
                    if (document.querySelectorAll("#cartTable tr[data-kode]").length === 0) {
                        document.getElementById("simpanWrapper").style.display = "none";
                    }                   
                }
            });
        });
    });

    document.getElementById("diskon")?.addEventListener("input",updateTotals);
}

// hitung total akhir saat diskon diubah
const diskonField = document.getElementById("diskon");
const totalAkhirLbl = document.getElementById("totalAkhir");
if (diskonField) {
    diskonField.addEventListener("input", function() {
        let diskon = parseFloat(diskonField.value) || 0;
        let maxDiskon = parseFloat(customerSelect.options[customerSelect.selectedIndex].dataset.discount || 0);
    
        if (diskon > maxDiskon) {
            alert(`Diskon tidak boleh lebih dari ${maxDiskon}% untuk customer ini`);
            diskonField.value = maxDiskon;
            diskon = maxDiskon;
        }
    
        let total = parseFloat(document.getElementById("totalSubtotal").innerText.replace(/[^0-9,.]/g, '').replace(/\./g, '').replace(',', '.')) || 0;
        let after = total - (total * diskon / 100);
        totalAkhirLbl.innerText = "Rp " + formatAngka(after);
        totalAkhirLbl.classList.add("fw-bold", "text-success");
        document.getElementById("totalSubtotal").classList.add("fw-bold", "text-success");        
    });   
}

function updateTotals(){
    let total=0;
    document.querySelectorAll(".jumlah-item").forEach(span=>{
        let val=parseFloat(span.dataset.jumlah)||0;
        total+=val;
        span.innerText=formatAngka(val);
    });
    document.getElementById("totalSubtotal").innerText="Rp "+formatAngka(total);
    let diskon=parseFloat(document.getElementById("diskon").value)||0;
    document.getElementById("totalAkhir").innerText="Rp "+formatAngka(total*(1-diskon/100));
}

// load pertama → pilih item pertama otomatis
window.addEventListener("DOMContentLoaded", function() {
    if (itemSelect.options.length > 0) {
        itemSelect.selectedIndex = 0;
        updateHargaQty();
        document.getElementById("filterItem").focus();        
    }
    // jika ada cart, attach listener
    if (document.querySelectorAll("#cartTable .edit-qty, #cartTable .edit-harga").length > 0) {
        attachCartListeners();
    }
});
