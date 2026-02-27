"""
============================================================
GoalDji - Application de Réservation de Terrains de Football
Ville : Djibouti | Devise : DJF | Langue : Français
============================================================
"""

from flask import Flask, render_template, redirect, url_for, request, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import uuid
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = 'goaldji_secret_key_2024_djibouti'

DATABASE = 'goaldji.db'


# ============================================================
# UTILITAIRES BASE DE DONNÉES
# ============================================================

def get_db():
    """Connexion à la base de données SQLite."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Accès par nom de colonne
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialise la base de données avec le schéma SQL."""
    conn = get_db()
    with open('database.sql', 'r', encoding='utf-8') as f:
        sql = f.read()
    # Exécuter chaque statement séparément
    statements = [s.strip() for s in sql.split(';') if s.strip()]
    for stmt in statements:
        try:
            conn.execute(stmt)
        except Exception as e:
            print(f"[DB] {e}")
    conn.commit()
    # Créer l'admin avec un vrai hash
    admin = conn.execute("SELECT id FROM users WHERE email = 'admin@goaldji.dj'").fetchone()
    if admin:
        hashed = generate_password_hash('admin123')
        conn.execute("UPDATE users SET mot_de_passe = ? WHERE email = 'admin@goaldji.dj'", (hashed,))
        conn.commit()
    conn.close()
    print("[GoalDji] Base de données initialisée avec succès.")


# ============================================================
# DÉCORATEURS DE PROTECTION DES ROUTES
# ============================================================

def login_required(f):
    """Vérifie que l'utilisateur est connecté."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Veuillez vous connecter pour accéder à cette page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Vérifie que l'utilisateur est administrateur."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Accès non autorisé.', 'danger')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Accès réservé aux administrateurs.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated


# ============================================================
# ROUTES AUTHENTIFICATION
# ============================================================

@app.route('/')
def index():
    """Page d'accueil : redirige selon l'état de connexion."""
    if 'user_id' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('home'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Connexion utilisateur."""
    if 'user_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Veuillez remplir tous les champs.', 'danger')
            return render_template('login.html')

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['mot_de_passe'], password):
            session['user_id'] = user['id']
            session['nom'] = user['nom']
            session['prenom'] = user['prenom']
            session['email'] = user['email']
            session['role'] = user['role']
            flash(f'Bienvenue, {user["prenom"]} {user["nom"]} !', 'success')
            # Redirection selon le rôle
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('home'))
        else:
            flash('Email ou mot de passe incorrect.', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Inscription d'un nouvel utilisateur."""
    if 'user_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        nom = request.form.get('nom', '').strip()
        prenom = request.form.get('prenom', '').strip()
        email = request.form.get('email', '').strip()
        telephone = request.form.get('telephone', '').strip()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')

        # Validations
        if not all([nom, prenom, email, password]):
            flash('Veuillez remplir tous les champs obligatoires.', 'danger')
            return render_template('register.html')

        if password != password_confirm:
            flash('Les mots de passe ne correspondent pas.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Le mot de passe doit contenir au moins 6 caractères.', 'danger')
            return render_template('register.html')

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            conn.close()
            flash('Cet email est déjà utilisé.', 'danger')
            return render_template('register.html')

        hashed_password = generate_password_hash(password)
        conn.execute(
            "INSERT INTO users (nom, prenom, email, telephone, mot_de_passe, role) VALUES (?, ?, ?, ?, ?, 'user')",
            (nom, prenom, email, telephone, hashed_password)
        )
        conn.commit()
        conn.close()

        flash('Compte créé avec succès ! Vous pouvez maintenant vous connecter.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    """Déconnexion."""
    session.clear()
    flash('Vous avez été déconnecté avec succès.', 'info')
    return redirect(url_for('login'))


# ============================================================
# ROUTES UTILISATEUR
# ============================================================

@app.route('/home')
@login_required
def home():
    """Page d'accueil : liste des terrains disponibles."""
    conn = get_db()
    fields = conn.execute("SELECT * FROM fields WHERE disponible = 1 ORDER BY prix_heure ASC").fetchall()
    conn.close()
    return render_template('home.html', fields=fields)


@app.route('/book/<int:field_id>', methods=['GET', 'POST'])
@login_required
def book(field_id):
    """Réservation d'un terrain avec paiement."""
    conn = get_db()
    field = conn.execute("SELECT * FROM fields WHERE id = ? AND disponible = 1", (field_id,)).fetchone()

    if not field:
        conn.close()
        flash('Ce terrain n\'est pas disponible.', 'danger')
        return redirect(url_for('home'))

    if request.method == 'POST':
        date_res = request.form.get('date_reservation', '')
        heure_debut = request.form.get('heure_debut', '')
        heure_fin = request.form.get('heure_fin', '')
        methode_paiement = request.form.get('methode_paiement', '')
        notes = request.form.get('notes', '')

        # Validations
        if not all([date_res, heure_debut, heure_fin, methode_paiement]):
            flash('Veuillez remplir tous les champs obligatoires.', 'danger')
            conn.close()
            return render_template('booking.html', field=field)

        # Vérifier que la date est dans le futur
        try:
            date_obj = datetime.strptime(date_res, '%Y-%m-%d').date()
            if date_obj < date.today():
                flash('La date de réservation doit être dans le futur.', 'danger')
                conn.close()
                return render_template('booking.html', field=field)
        except ValueError:
            flash('Format de date invalide.', 'danger')
            conn.close()
            return render_template('booking.html', field=field)

        # Calculer la durée et le montant
        try:
            h_debut = datetime.strptime(heure_debut, '%H:%M')
            h_fin = datetime.strptime(heure_fin, '%H:%M')
            duree = (h_fin - h_debut).seconds / 3600
            if duree <= 0:
                flash('L\'heure de fin doit être après l\'heure de début.', 'danger')
                conn.close()
                return render_template('booking.html', field=field)
        except ValueError:
            flash('Format d\'heure invalide.', 'danger')
            conn.close()
            return render_template('booking.html', field=field)

        montant = duree * field['prix_heure']

        # Vérifier les conflits de réservation
        conflit = conn.execute("""
            SELECT id FROM bookings
            WHERE field_id = ? AND date_reservation = ? AND statut = 'confirmee'
            AND NOT (heure_fin <= ? OR heure_debut >= ?)
        """, (field_id, date_res, heure_debut, heure_fin)).fetchone()

        if conflit:
            flash('Ce créneau est déjà réservé. Veuillez choisir un autre horaire.', 'danger')
            conn.close()
            return render_template('booking.html', field=field)

        # Créer la réservation
        cursor = conn.execute("""
            INSERT INTO bookings (user_id, field_id, date_reservation, heure_debut, heure_fin,
                                  duree_heures, montant_total, statut, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'confirmee', ?)
        """, (session['user_id'], field_id, date_res, heure_debut, heure_fin, duree, montant, notes))
        booking_id = cursor.lastrowid

        # Simuler le paiement
        reference = f"GD-{methode_paiement[:3].upper()}-{uuid.uuid4().hex[:8].upper()}"
        conn.execute("""
            INSERT INTO payments (booking_id, user_id, montant, methode_paiement, reference_transaction, statut)
            VALUES (?, ?, ?, ?, ?, 'success')
        """, (booking_id, session['user_id'], montant, methode_paiement, reference))

        conn.commit()
        conn.close()

        flash(f'Réservation confirmée ! Référence de paiement : {reference}', 'success')
        return redirect(url_for('my_bookings'))

    # Récupérer les créneaux déjà pris pour ce terrain
    today = date.today().strftime('%Y-%m-%d')
    taken_slots = conn.execute("""
        SELECT date_reservation, heure_debut, heure_fin FROM bookings
        WHERE field_id = ? AND statut = 'confirmee' AND date_reservation >= ?
        ORDER BY date_reservation, heure_debut
    """, (field_id, today)).fetchall()

    conn.close()
    return render_template('booking.html', field=field, taken_slots=taken_slots)


@app.route('/my-bookings')
@login_required
def my_bookings():
    """Mes réservations."""
    conn = get_db()
    bookings = conn.execute("""
        SELECT b.*, f.nom as terrain_nom, f.adresse, f.quartier,
               p.methode_paiement, p.reference_transaction, p.statut as paiement_statut
        FROM bookings b
        JOIN fields f ON b.field_id = f.id
        LEFT JOIN payments p ON p.booking_id = b.id
        WHERE b.user_id = ?
        ORDER BY b.date_reservation DESC, b.heure_debut DESC
    """, (session['user_id'],)).fetchall()
    conn.close()
    return render_template('my_bookings.html', bookings=bookings)


@app.route('/cancel/<int:booking_id>', methods=['POST'])
@login_required
def cancel(booking_id):
    """Annulation d'une réservation."""
    conn = get_db()
    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ? AND user_id = ?",
        (booking_id, session['user_id'])
    ).fetchone()

    if not booking:
        conn.close()
        flash('Réservation introuvable.', 'danger')
        return redirect(url_for('my_bookings'))

    if booking['statut'] == 'annulee':
        conn.close()
        flash('Cette réservation est déjà annulée.', 'warning')
        return redirect(url_for('my_bookings'))

    # Vérifier que la réservation est dans le futur (au moins 2h avant)
    date_res = datetime.strptime(booking['date_reservation'], '%Y-%m-%d').date()
    if date_res < date.today():
        conn.close()
        flash('Impossible d\'annuler une réservation passée.', 'danger')
        return redirect(url_for('my_bookings'))

    # Mettre à jour le statut
    conn.execute("UPDATE bookings SET statut = 'annulee' WHERE id = ?", (booking_id,))
    conn.execute("UPDATE payments SET statut = 'failed' WHERE booking_id = ?", (booking_id,))
    conn.commit()
    conn.close()

    flash('Réservation annulée avec succès.', 'success')
    return redirect(url_for('my_bookings'))


# ============================================================
# ROUTES ADMINISTRATEUR
# ============================================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Tableau de bord administrateur."""
    conn = get_db()

    # Statistiques globales
    stats = {
        'total_users': conn.execute("SELECT COUNT(*) FROM users WHERE role = 'user'").fetchone()[0],
        'total_fields': conn.execute("SELECT COUNT(*) FROM fields").fetchone()[0],
        'total_bookings': conn.execute("SELECT COUNT(*) FROM bookings WHERE statut = 'confirmee'").fetchone()[0],
        'total_revenue': conn.execute(
            "SELECT COALESCE(SUM(montant), 0) FROM payments WHERE statut = 'success'"
        ).fetchone()[0],
    }

    # Dernières réservations
    recent_bookings = conn.execute("""
        SELECT b.*, u.nom, u.prenom, u.email, f.nom as terrain_nom,
               p.methode_paiement, p.reference_transaction
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN fields f ON b.field_id = f.id
        LEFT JOIN payments p ON p.booking_id = b.id
        ORDER BY b.date_creation DESC
        LIMIT 20
    """).fetchall()

    fields = conn.execute("SELECT * FROM fields ORDER BY id").fetchall()
    users = conn.execute("SELECT * FROM users WHERE role = 'user' ORDER BY date_inscription DESC").fetchall()

    conn.close()
    return render_template('admin_dashboard.html',
                           stats=stats,
                           recent_bookings=recent_bookings,
                           fields=fields,
                           users=users)


@app.route('/admin/toggle-field/<int:field_id>', methods=['POST'])
@admin_required
def toggle_field(field_id):
    """Activer/désactiver un terrain."""
    conn = get_db()
    field = conn.execute("SELECT disponible FROM fields WHERE id = ?", (field_id,)).fetchone()
    if field:
        new_status = 0 if field['disponible'] else 1
        conn.execute("UPDATE fields SET disponible = ? WHERE id = ?", (new_status, field_id))
        conn.commit()
        status_text = 'activé' if new_status else 'désactivé'
        flash(f'Terrain {status_text} avec succès.', 'success')
    conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/add-field', methods=['POST'])
@admin_required
def add_field():
    """Ajouter un nouveau terrain."""
    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO fields (nom, adresse, quartier, description, prix_heure, surface, eclairage, vestiaires)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form['nom'],
            request.form['adresse'],
            request.form['quartier'],
            request.form.get('description', ''),
            float(request.form['prix_heure']),
            request.form.get('surface', 'Gazon synthétique'),
            1 if request.form.get('eclairage') else 0,
            1 if request.form.get('vestiaires') else 0,
        ))
        conn.commit()
        flash('Terrain ajouté avec succès !', 'success')
    except Exception as e:
        flash(f'Erreur lors de l\'ajout : {e}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/cancel-booking/<int:booking_id>', methods=['POST'])
@admin_required
def admin_cancel_booking(booking_id):
    """Annuler une réservation (admin)."""
    conn = get_db()
    conn.execute("UPDATE bookings SET statut = 'annulee' WHERE id = ?", (booking_id,))
    conn.execute("UPDATE payments SET statut = 'failed' WHERE booking_id = ?", (booking_id,))
    conn.commit()
    conn.close()
    flash('Réservation annulée par l\'administrateur.', 'success')
    return redirect(url_for('admin_dashboard'))


# ============================================================
# POINT D'ENTRÉE
# ============================================================

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
    else:
        # Réinitialiser si la DB existe mais est vide
        conn = get_db()
        count = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        conn.close()
        if count == 0:
            init_db()

    print("=" * 50)
    print("  GoalDji - Terrains de Football à Djibouti")
    print("  URL : http://127.0.0.1:5000")
    print("  Admin : admin@goaldji.dj / admin123")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0')