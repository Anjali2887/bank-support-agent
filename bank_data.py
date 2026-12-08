"""Chapter 5: fake data for "Example Bank". Fictional customers, written for this course.
In a real bank these would be calls to core-banking APIs, never a Python dict.
"""

CUSTOMERS = {
    "C1001": {
        "name": "Meera Nair",
        "balance": 84250.75,
        "cards": {"4417": "active", "9902": "active"},
        "transactions": [
            {"date": "2026-11-24", "description": "UPI to Fresh Mart", "amount": -1240.00},
            {"date": "2026-11-23", "description": "Salary credit", "amount": 95000.00},
            {"date": "2026-11-22", "description": "ATM withdrawal", "amount": -5000.00},
            {"date": "2026-11-21", "description": "Card 4417 at BookNest", "amount": -899.00},
            {"date": "2026-11-20", "description": "NEFT to R. Nair", "amount": -15000.00},
        ],
    },
    "C1002": {
        "name": "Arjun Rao",
        "balance": 12980.10,
        "cards": {"7731": "active"},
        "transactions": [
            {"date": "2026-11-24", "description": "Card 7731 at CityFuel", "amount": -2100.00},
            {"date": "2026-11-22", "description": "UPI from S. Rao", "amount": 4000.00},
        ],
    },
}
