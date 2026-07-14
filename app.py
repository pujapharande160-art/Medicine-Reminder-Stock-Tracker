from flask import Flask, render_template, request, jsonify
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

app = Flask(__name__)

# Database file for storing medicines
DATA_FILE = "medicines_data.json"

def load_medicines():
    """Load medicines from JSON file"""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                return json.load(f)
        except:
            return []
    return []

def save_medicines(medicines):
    """Save medicines to JSON file"""
    with open(DATA_FILE, 'w') as f:
        json.dump(medicines, f, indent=4)

@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')

@app.route('/api/medicines', methods=['GET'])
def get_medicines():
    """Get all medicines"""
    medicines = load_medicines()
    return jsonify(medicines)

@app.route('/api/medicines', methods=['POST'])
def add_medicine():
    """Add a new medicine"""
    try:
        data = request.json
        medicines = load_medicines()
        
        # Generate unique ID
        med_id = max([int(m.get('id', 0)) for m in medicines] + [0]) + 1
        
        new_medicine = {
            'id': str(med_id),
            'name': data.get('name', ''),
            'dosage': data.get('dosage', ''),
            'frequency': data.get('frequency', ''),
            'times': data.get('times', []),
            'stock': int(data.get('stock', 0)),
            'unit': data.get('unit', 'tablets'),
            'expiry_date': data.get('expiry_date', ''),
            'reminder_enabled': data.get('reminder_enabled', True),
            'last_taken': None,
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'notes': data.get('notes', '')
        }
        
        medicines.append(new_medicine)
        save_medicines(medicines)
        return jsonify({'success': True, 'medicine': new_medicine}), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/medicines/<medicine_id>', methods=['PUT'])
def update_medicine(medicine_id):
    """Update a medicine"""
    try:
        data = request.json
        medicines = load_medicines()
        
        for medicine in medicines:
            if medicine['id'] == medicine_id:
                medicine['name'] = data.get('name', medicine['name'])
                medicine['dosage'] = data.get('dosage', medicine['dosage'])
                medicine['frequency'] = data.get('frequency', medicine['frequency'])
                medicine['times'] = data.get('times', medicine['times'])
                medicine['stock'] = int(data.get('stock', medicine['stock']))
                medicine['unit'] = data.get('unit', medicine['unit'])
                medicine['expiry_date'] = data.get('expiry_date', medicine['expiry_date'])
                medicine['reminder_enabled'] = data.get('reminder_enabled', medicine['reminder_enabled'])
                medicine['notes'] = data.get('notes', medicine.get('notes', ''))
                
                save_medicines(medicines)
                return jsonify({'success': True, 'medicine': medicine})
        
        return jsonify({'success': False, 'error': 'Medicine not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/medicines/<medicine_id>', methods=['DELETE'])
def delete_medicine(medicine_id):
    """Delete a medicine"""
    try:
        medicines = load_medicines()
        medicines = [m for m in medicines if m['id'] != medicine_id]
        save_medicines(medicines)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/medicines/<medicine_id>/take', methods=['POST'])
def take_medicine(medicine_id):
    """Mark medicine as taken and update stock"""
    try:
        medicines = load_medicines()
        
        for medicine in medicines:
            if medicine['id'] == medicine_id:
                # Reduce stock
                if medicine['stock'] > 0:
                    medicine['stock'] -= 1
                
                # Update last taken time
                medicine['last_taken'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                save_medicines(medicines)
                
                # Check if stock is low
                stock_low = medicine['stock'] <= 10
                
                return jsonify({
                    'success': True,
                    'medicine': medicine,
                    'stock_low': stock_low,
                    'message': f"Medicine taken! Stock remaining: {medicine['stock']} {medicine['unit']}"
                })
        
        return jsonify({'success': False, 'error': 'Medicine not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/medicines/<medicine_id>/refill', methods=['POST'])
def refill_medicine(medicine_id):
    """Refill medicine stock"""
    try:
        data = request.json
        quantity = int(data.get('quantity', 0))
        medicines = load_medicines()
        
        for medicine in medicines:
            if medicine['id'] == medicine_id:
                medicine['stock'] += quantity
                save_medicines(medicines)
                return jsonify({
                    'success': True,
                    'medicine': medicine,
                    'message': f"Stock refilled! New stock: {medicine['stock']} {medicine['unit']}"
                })
        
        return jsonify({'success': False, 'error': 'Medicine not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Get statistics about medicines"""
    try:
        medicines = load_medicines()
        
        stats = {
            'total_medicines': len(medicines),
            'low_stock': sum(1 for m in medicines if int(m.get('stock', 0)) <= 10),
            'expired': 0,
            'total_stock': sum(int(m.get('stock', 0)) for m in medicines),
            'expiring_soon': 0
        }
        
        today = datetime.now().date()
        
        for medicine in medicines:
            if medicine.get('expiry_date'):
                try:
                    expiry = datetime.strptime(medicine['expiry_date'], '%Y-%m-%d').date()
                    if expiry < today:
                        stats['expired'] += 1
                    elif (expiry - today).days <= 30:
                        stats['expiring_soon'] += 1
                except:
                    pass
        
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)
