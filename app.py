from flask import Flask, render_template, request, redirect, url_for, session, g, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import joblib
import logging
import traceback
import os
from datetime import datetime


app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'replace_with_a_random_secret')
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'fitness.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


db = SQLAlchemy(app)


# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    
    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)


class Measurement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    weight = db.Column(db.Float)
    height = db.Column(db.Float)
    bmi = db.Column(db.Float)
    heart_rate = db.Column(db.Integer)
    steps_per_day = db.Column(db.Integer)
    calories_burned = db.Column(db.Float)
    predicted_label = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


MODEL_PATH = os.path.join(BASE_DIR, 'model.pkl')
model = None

print(f'🔍 Looking for model at: {MODEL_PATH}')
print(f'📁 Model exists: {os.path.exists(MODEL_PATH)}')

if os.path.exists(MODEL_PATH):
    try:
        model = joblib.load(MODEL_PATH)
        print(f'✅ Model loaded successfully: {type(model)}')
    except Exception as e:
        print(f'❌ Failed to load model: {e}')
        logging.exception('Failed to load model from %s', MODEL_PATH)
        model = None
else:
    print(f'❌ model.pkl not found at {MODEL_PATH}')
    print('🔧 To fix: Run: python model_train.py')
    logging.error('model.pkl not found. Run model_train.py to generate it.')


try:
    decorator = app.before_first_request
except AttributeError:
    with app.app_context():
        db.create_all()
else:
    @decorator
    def create_tables():
        db.create_all()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/hi')
def index_hi():
    """Hindi version of the landing page"""
    return render_template('index_hi.html')


@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        age = request.form.get('age')
        gender = request.form.get('gender')
        
        if not username or not password:
            return render_template('register.html', error='Username and password are required')
        
        user = User(username=username)
        if age:
            try:
                user.age = int(age)
            except ValueError:
                pass
        if gender:
            user.gender = gender
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            return redirect(url_for('login'))
        except:
            return render_template('register.html', error='Username already exists')
            
    return render_template('register.html')


@app.before_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = User.query.get(user_id)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session.clear()
            session['user_id'] = user.id
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid username or password')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if getattr(g, 'user', None) is None:
        return redirect(url_for('login'))

    user = g.user
    message = None
    confidence_percentage = 0
    if request.method == 'POST':
        try:
            raw_weight = float(request.form.get('weight'))
            raw_height = float(request.form.get('height'))
            heart_rate = int(request.form.get('heart_rate'))
            steps = int(request.form.get('steps_per_day'))
            calories = float(request.form.get('calories_burned'))
        except (TypeError, ValueError):
            message = 'Please provide valid numeric values.'
            measurements = Measurement.query.filter_by(user_id=user.id).order_by(Measurement.id.desc()).all()
            return render_template('dashboard.html', user=user, measurements=measurements, message=message)

        weight = raw_weight
        height = raw_height
        unit_notes = []

        # Height handling
        if height <= 3:  
            height = height * 100.0
            unit_notes.append('Interpreted height as meters and converted to cm.')
        elif 3 < height < 50: 
            height = height * 2.54
            unit_notes.append('Interpreted height as inches and converted to cm.')

        # Weight handling
        if weight > 250: 
            weight = weight * 0.45359237
            unit_notes.append('Interpreted weight as pounds and converted to kg.')

        bmi = weight / ((height/100.0)**2) if height > 0 else 0

        if bmi > 40:
            unit_notes.append('BMI is very high — please verify your inputs and units.')

        pred_label = 'No prediction available'
        pred_numeric = None
        confidence_percentage = 0
        
        if model is None:
            logging.error('❌ Model not loaded from %s', MODEL_PATH)
            message = '⚠️ ML model not loaded. Run: python model_train.py'
        else:
            try:
                user_age = user.age if user.age is not None else 30  # Default age if not set
                X = [[user_age, weight, height, bmi, heart_rate, steps, calories]]
                
                logging.info('🔍 Prediction input: age=%s, weight=%.2f, height=%.2f, bmi=%.2f, hr=%d, steps=%d, cal=%.2f',
                             user_age, weight, height, bmi, heart_rate, steps, calories)
                
                # Make prediction
                pred = model.predict(X)
                raw_pred = pred[0]
                
                logging.info('📊 Raw prediction: %s (type: %s)', raw_pred, type(raw_pred).__name__)
                
                # Convert to int for mapping
                try:
                    pred_numeric = int(raw_pred)
                except (ValueError, TypeError) as e:
                    logging.warning('Could not convert prediction to int: %s', e)
                    pred_numeric = None
                
                # Map numeric prediction to label
                label_map = {0: 'Low', 1: 'Moderate', 2: 'High'}
                if pred_numeric in label_map:
                    pred_label = label_map[pred_numeric]
                    logging.info('✅ Prediction mapped: %d → %s', pred_numeric, pred_label)
                else:
                    pred_label = 'No prediction available'
                    logging.warning('Prediction value %s not in label_map', pred_numeric)
                
                try:
                    if hasattr(model, 'predict_proba'):
                        proba = model.predict_proba(X)
                        logging.info('📊 Probabilities: %s', proba[0])
                        
                        predicted_class_confidence = float(proba[0][pred_numeric])
                        confidence_percentage = round(predicted_class_confidence * 100, 1)
                        
                        logging.info('✅ Confidence score: %.1f%%', confidence_percentage)
                    else:
                        if hasattr(model, 'decision_function'):
                            logging.info('⚠️ Model does not support predict_proba; using decision_function')
                            decisions = model.decision_function(X)
                            confidence_percentage = round((decisions[0] + 1) / 2 * 100, 1)
                            confidence_percentage = max(0, min(100, confidence_percentage))
                            logging.info('✅ Decision function score: %.1f%%', confidence_percentage)
                        else:
                            logging.warning('⚠️ Model does not support predict_proba or decision_function; using default 75%%')
                            confidence_percentage = 75.0
                except Exception as e:
                    logging.warning('⚠️ Could not calculate confidence: %s; using default 75%%', str(e))
                    confidence_percentage = 75.0
                    
            except Exception as e:
                logging.exception('❌ Prediction error: %s', str(e))
                pred_label = 'No prediction available'
                message = f'Prediction error: {str(e)}'
                confidence_percentage = 0

        m = Measurement(
            user_id=user.id,
            weight=weight,
            height=height,
            bmi=bmi,
            heart_rate=heart_rate,
            steps_per_day=steps,
            calories_burned=calories,
            predicted_label=pred_label,
            created_at=datetime.utcnow()
        )
        db.session.add(m)
        db.session.commit()
        logging.info('💾 Measurement saved: id=%d, label=%s, bmi=%.2f, confidence=%.1f%%', m.id, pred_label, bmi, confidence_percentage)
        
        if pred_label != 'No prediction available':
            message = f'✅ Prediction: {pred_label} (Confidence: {confidence_percentage}%, BMI: {bmi:.1f})'
        else:
            message = f'⚠️ Measurement saved (prediction unavailable). Check logs.'
        
        if unit_notes:
            message += ' | ' + ' | '.join(unit_notes)

    measurements = Measurement.query.filter_by(user_id=user.id).order_by(Measurement.id.desc()).all()
    demo_mode = session.get('demo', False)
    return render_template('dashboard.html', user=user, measurements=measurements, message=message, demo_mode=demo_mode, confidence_percentage=confidence_percentage)



@app.route('/demo')
def demo():
    demo_username = os.environ.get('DEMO_USERNAME', 'demo')
    demo = User.query.filter_by(username=demo_username).first()
    if demo is None:
        demo = User(username=demo_username)
        demo.set_password(os.environ.get('DEMO_PASSWORD', 'demo'))
        demo.age = 30
        demo.gender = 'Other'
        db.session.add(demo)
        db.session.commit()

    session.clear()
    session['user_id'] = demo.id
    session['demo'] = True
    return redirect(url_for('dashboard'))

@app.context_processor
def inject_now():
    """Provide `now()` to templates so they can render the current year safely."""
    return {'now': datetime.utcnow}

@app.route('/assests/<path:filename>')
def assests(filename):
    """Return a file from the local `assests` directory.

    Example: `/assests/fitness.png` will serve the file
    `./assests/fitness.png` relative to the application base dir.
    """
    return send_from_directory(os.path.join(BASE_DIR, 'assests'), filename)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)