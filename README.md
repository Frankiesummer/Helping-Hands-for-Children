# Children's Hope Foundation - Flask Donation Website

A comprehensive donation management system built with Flask, featuring user management, transaction tracking, inventory management, and community ratings.

## Features

### User Management (UC1-UC5)
- User registration and authentication
- Profile management (create, read, update, delete)
- Role-based access (donor, recipient, admin)
- User statistics with visual charts

### Transaction Management (UC6-UC9)
- Monetary and item donations
- Transaction CRUD operations
- Admin transaction management
- Transaction statistics and reporting

### Inventory Management (UC10-UC13)
- Item donation tracking
- Category and condition management
- Inventory statistics
- Item availability tracking

### Rating System (UC14-UC18)
- Donation rating and reviews
- Community feedback system
- Rating statistics and analytics
- Helpful rating tracking

## Technology Stack

- **Backend**: Flask, SQLAlchemy, Flask-Login
- **Frontend**: Bootstrap 5, Chart.js, Font Awesome
- **Database**: SQLite (easily configurable for PostgreSQL/MySQL)
- **Authentication**: Flask-Login with password hashing

## Installation

1. **Clone or download the project files**

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Access the website**:
   - Open your browser and go to `http://localhost:5000`
   - Default admin account: `admin@example.com` / `admin123`

## Project Structure

```
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── templates/                      # HTML templates
│   ├── base.html                  # Base template
│   ├── index.html                 # Homepage
│   ├── register.html              # User registration
│   ├── login.html                 # User login
│   ├── dashboard.html             # User dashboard
│   ├── profile.html               # User profile
│   ├── edit_profile.html          # Edit profile
│   ├── donate.html                # Make donation
│   ├── inventory.html             # View inventory
│   ├── add_inventory.html         # Add inventory item
│   ├── edit_inventory.html        # Edit inventory item
│   ├── ratings.html               # View ratings
│   ├── add_rating.html            # Add rating
│   ├── view_ratings.html          # View specific ratings
│   └── admin/                     # Admin templates
│       ├── dashboard.html         # Admin dashboard
│       ├── users.html             # User management
│       ├── transactions.html      # Transaction management
│       ├── edit_transaction.html  # Edit transaction
│       ├── user_stats.html        # User statistics
│       ├── transaction_stats.html # Transaction statistics
│       ├── inventory_stats.html   # Inventory statistics
│       └── rating_stats.html      # Rating statistics
└── static/
    └── css/
        └── style.css              # Custom styles
```

## Database Models

### User
- Personal information (name, email, age, gender)
- Role-based access control
- Activity tracking

### Transaction
- Donation records (monetary/item)
- Donor and recipient tracking
- Status management

### InventoryItem
- Item details and categorization
- Condition tracking
- Availability status

### Rating
- Star ratings (1-5)
- Comments and feedback
- Helpful vote tracking

## Key Features

### 12+ Pages Implementation
1. **Homepage** - Welcome and overview
2. **Registration** - New user signup
3. **Login** - User authentication
4. **Dashboard** - User activity overview
5. **Profile** - User profile view
6. **Edit Profile** - Profile modification
7. **Donate** - Make donations
8. **Inventory** - Browse items
9. **Add Inventory** - Add new items
10. **Edit Inventory** - Modify items
11. **Ratings** - View user ratings
12. **Add Rating** - Submit ratings
13. **Admin Dashboard** - System overview
14. **User Management** - Admin user control
15. **Transaction Management** - Admin transaction control
16. **Statistics Pages** - Multiple chart views

### Visual Analytics
- User demographics (gender, age groups)
- Transaction trends and patterns
- Inventory distribution
- Rating analytics
- Interactive charts using Chart.js

### Security Features
- Password hashing
- Session management
- Role-based access control
- Input validation
- CSRF protection ready

## Usage

### For Donors
1. Register as a donor
2. Browse recipients or inventory needs
3. Make monetary or item donations
4. Track donation history
5. Manage donated items

### For Recipients
1. Register as a recipient
2. View received donations
3. Rate donation experiences
4. Provide feedback to community

### For Administrators
1. Monitor system activity
2. Manage users and transactions
3. View comprehensive statistics
4. Generate reports and analytics

## Customization

The application is designed to be easily customizable:

- **Database**: Change SQLite to PostgreSQL/MySQL in app.py
- **Styling**: Modify static/css/style.css for custom themes
- **Features**: Add new models and routes as needed
- **Email**: Integrate email notifications
- **Payment**: Add payment gateway integration

## Development Notes

- Responsive design optimized for desktop (1024x768+)
- Bootstrap 5 for consistent UI components
- Chart.js for interactive data visualization
- Font Awesome for icons
- Clean, modular code structure
- Comprehensive error handling
- Admin tools for system management

## Future Enhancements

- Email notifications
- Payment gateway integration
- Advanced search and filtering
- Mobile app API
- Multi-language support
- Advanced reporting features
- Social media integration

This Flask application provides a complete donation management system with all 18 use cases implemented across 12+ pages, featuring modern web design, comprehensive functionality, and robust admin tools.