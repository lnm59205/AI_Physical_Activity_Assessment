import sys
import os
import socket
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
    print("[+] Giao diện Web (Máy tính): http://127.0.0.1:8000")
    lan_ip = "127.0.0.1"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            lan_ip = s.getsockname()[0]
    except Exception:
        pass
    print(f"[+] Mở trên Điện thoại (Cùng Wi-Fi): http://{lan_ip}:8000")
    print("[+] Tính năng hỗ trợ:")
    print("    1. Camera trực tiếp (Webcam real-time với MediaPipe Pose + One-Euro Filter)")
    print("    2. Tải lên video phân tích (.mp4, .avi, .mov) xuất video gắn HUD và báo cáo lỗi")
    print("    3. Huấn luyện viên AI bằng giọng nói tiếng Việt (Audio Coach)")
    print("\nNhấn Ctrl + C để dừng hệ thống.\n")

    # Tự động mở trình duyệt sau 1.5 giây
    def open_browser():
        import time
        time.sleep(1.5)
        webbrowser.open("http://127.0.0.1:8000")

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
