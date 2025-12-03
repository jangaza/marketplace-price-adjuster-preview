# Marketplace Price Adjuster

A Python-based utility for automating price adjustments and sales boosting on the Kinguin marketplace.

## Features

- **Automated Repricing:** Fetches active offers and adjusts prices based on competitive data.
- **Sales Boosting:** Automatically modifies "Sales Booster" settings (e.g., bid amounts) to optimize visibility.
- **Secure Auth:** Handles encrypted API tokens with automatic refreshing.
- **Notifications:** Integration with Pushsafer for critical alerts and error reporting.

## Setup

1.  **Dependencies:** Managed via `uv`. Run `uv sync` to install.
2.  **Environment:** Create a `.env` file with the following variables:
    ```env
    ENVIRONMENT=production
    PUSHSAFER_TOKEN=your_token_here
    DECRYPTION_PASSWORD=your_password_here
    ```
3.  **Data:** Ensure `kg_data_encrypted.txt` is present in the database path defined in `config.py`.

## Usage

Run the main script to start the repricing loop:

```bash
python kg_apiNEW.py
```

The script runs indefinitely, waking up every ~13 minutes to process offers.
