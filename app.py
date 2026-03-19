import sqlite3
from hashids import Hashids
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'clave-secreta-pro-123'

hashids = Hashids(salt=app.config['SECRET_KEY'], min_length=6)

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/', methods=('GET', 'POST'))
def index():
    conn = get_db_connection()
    short_url = None

    if request.method == 'POST':
        url = request.form['url']
        custom_id = request.form['custom_id'].strip()

        if url:
            # no se repiten alias
            if custom_id:
                existing = conn.execute('SELECT id FROM urls WHERE short_id = ?', (custom_id,)).fetchone()
                if existing:
                    return "<h1>Error</h1><p>Ese alias ya está en uso. Elige otro.</p><a href='/'>Volver</a>"
                final_id = custom_id
            else:
                final_id = None # se genera después con Hashids

            # se inserta la url
            cursor = conn.execute('INSERT INTO urls (original_url, short_id) VALUES (?, ?)', (url, final_id))
            conn.commit()
            
            # si no hay alias
            if not final_id:
                db_id = cursor.lastrowid
                final_id = hashids.encode(db_id)
                conn.execute('UPDATE urls SET short_id = ? WHERE id = ?', (final_id, db_id))
                conn.commit()

            short_url = request.host_url + final_id

    urls = conn.execute('SELECT * FROM urls ORDER BY created DESC').fetchall()
    conn.close()
    return render_template('index.html', short_url=short_url, urls=urls)

@app.route('/<id>')
def url_redirect(id):
    conn = get_db_connection()
    # busqueda por short_id
    url_data = conn.execute('SELECT original_url, id FROM urls WHERE short_id = ?', (id,)).fetchone()
    
    if url_data:
        conn.execute('UPDATE urls SET clicks = clicks + 1 WHERE id = ?', (url_data['id'],))
        conn.commit()
        conn.close()
        url = url_data['original_url']
        return redirect(url if url.startswith('http') else 'http://' + url)
    
    conn.close()
    return "URL no encontrada", 404

@app.route('/delete/<int:id>', methods=('POST',))
def delete(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM urls WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)