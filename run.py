from app import create_app, db
from app.models import User, Order, Vehicle, Driver, Review, Settlement

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db, 
        'User': User, 
        'Order': Order, 
        'Vehicle': Vehicle, 
        'Driver': Driver,
        'Review': Review,
        'Settlement': Settlement
    }

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
