#!/bin/bash

# Function to load environment variables from .env file
load_env() {
    if [ -f .env ]; then
        echo "Loading environment variables from .env"
        set -a  # automatically export all variables
        source .env
        set +a  # stop automatically exporting
        echo "Environment variables loaded successfully"
    else
        echo "Error: .env file not found"
        exit 1
    fi
}

# Only load environment variables if script is being sourced
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    echo "This script should be sourced, not executed directly."
    echo "Usage: source scripts/load_env.sh"
    echo "   or: . scripts/load_env.sh"
    exit 1
fi

# Load environment variables
load_env 