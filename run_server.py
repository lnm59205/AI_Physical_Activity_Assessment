import sys
import webbrowser
import uvicorn

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def main():
    print("=" * 70)
    print("  HỆ THỐNG PHÂN TÍCH VÀ ĐÁNH GIÁ HOẠT ĐỘNG THỂ CHẤT BẰNG AI")
    print("  Đề án tốt nghiệp: Lê Ngọc Minh - GVHD: Thầy Hiếu Lê")
    print("=" * 70)
    print("\n[+] Đang khởi động Server FastAPI & WebSocket...")
    demo_url = "http://127.0.0.1:8000/demo"
    print(f"[+] Bản demo: {demo_url}")
    print("    1. Webcam chấm Squat và Push-up theo từng rep")
    print("    2. Kiểm thử video và xem lại khung xương cùng lỗi")
    print("\nNhấn Ctrl + C để dừng hệ thống.\n")

    # Tự động mở trình duyệt sau 1.5 giây
    def open_browser():
        import time
        time.sleep(1.5)
        webbrowser.open(demo_url)

    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    uvicorn.run(
        "server.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()
