import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Fallback to manual dotenv loading if python-dotenv is not installed
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip().strip("'").strip('"')

def get_hf_token() -> str:
    """
    Load environment variables from the .env file and retrieve the Hugging Face API token.
    
    Returns:
        str: The Hugging Face API token.
        
    Raises:
        ValueError: If HF_API_TOKEN is not found or is empty in the environment.
    """
    # Load the .env file
    load_dotenv()
    
    token = os.getenv("HF_API_TOKEN")
    if not token or token.strip() == "":
        raise ValueError(
            "❌ Không tìm thấy biến môi trường 'HF_API_TOKEN' hoặc token bị bỏ trống trong file .env!\n"
            "Vui lòng thêm dòng 'HF_API_TOKEN=your_token_here' vào file .env."
        )
        
    return token.strip()
