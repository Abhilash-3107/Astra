#!/usr/bin/env python3
"""
Quick launcher for the Streamlit demo
"""

import subprocess
import sys
import os

def main():
    """Launch the Streamlit demo"""
    
    print("🚀 Starting Customer Support Agent Demo...")
    print("=" * 50)
    
    # Check if streamlit is installed
    try:
        import streamlit
        print("✅ Streamlit found")
    except ImportError:
        print("❌ Streamlit not found. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "streamlit>=1.28.0"])
        print("✅ Streamlit installed")
    
    # Set environment variables for demo
    os.environ["STREAMLIT_SERVER_HEADLESS"] = "true"
    os.environ["STREAMLIT_SERVER_PORT"] = "8501"
    
    print("🎯 Demo Features:")
    print("  • 8 enterprise test scenarios")
    print("  • Interactive ticket processing")
    print("  • Real-time AI agent execution")
    print("  • Enhanced prompting showcase")
    print("  • 11-stage workflow visualization")
    print()
    print("🌐 Opening demo at: http://localhost:8501")
    print("💡 Press Ctrl+C to stop the demo")
    print("=" * 50)
    
    # Launch streamlit
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "streamlit_demo.py",
            "--server.headless", "true",
            "--server.port", "8501",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Demo stopped. Thanks for trying our Customer Support Agent!")

if __name__ == "__main__":
    main()
