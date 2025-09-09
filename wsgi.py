# wsgi.py

from app import app
from waitress import serve

if __name__ == "__main__":
    # Waitress akan melayani aplikasi Flask Anda.
    # host='0.0.0.0' akan mengizinkan akses dari jaringan lokal dan eksternal.
    # port=5000 adalah port standar Flask.
    serve(app, host='0.0.0.0', port=5000)

