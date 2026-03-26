import sys
import mysql.connector
import datetime
import Quanlikytuc_rc  # Tài nguyên icon
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableWidgetItem,
                             QFrame, QVBoxLayout, QLabel, QGridLayout, QMessageBox, QHeaderView)
from PyQt5 import uic
from PyQt5.QtCore import Qt, QDate


class QuanLyTayGioi(QMainWindow):
    def __init__(self):
        super().__init__()

        # --- 1. LOAD GIAO DIỆN (Từ thư mục Quanlikytuc ui) ---
        self.ui = uic.loadUi("Quanlikytuc ui/main_window.ui", self)
        self.page_home = uic.loadUi("Quanlikytuc ui/page_dashboard.ui")
        self.page_sv_phong = uic.loadUi("Quanlikytuc ui/page_sinhvien_phong.ui")
        self.page_services = uic.loadUi("Quanlikytuc ui/page_dichvu_sudung.ui")
        self.page_ve_xe = uic.loadUi("Quanlikytuc ui/page_ve_xe.ui")
        self.page_khach = uic.loadUi("Quanlikytuc ui/page_khach_tham.ui")

        self.ui.mainContent.addWidget(self.page_home)
        self.ui.mainContent.addWidget(self.page_sv_phong)
        self.ui.mainContent.addWidget(self.page_services)
        self.ui.mainContent.addWidget(self.page_ve_xe)
        self.ui.mainContent.addWidget(self.page_khach)

        # --- 2. CẤU HÌNH DATABASE ---
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '123456',
            'database': 'quanlykituc'
        }
        self.connect_db()

        # --- 3. THIẾT LẬP CÀI ĐẶT BAN ĐẦU ---
        self.setup_service_controls()

        # --- 4. KẾT NỐI SỰ KIỆN (EVENTS) ---
        # Điều hướng Sidebar
        self.ui.btn_dashboard.clicked.connect(self.show_dashboard)
        self.ui.btn_sinhvien_phong.clicked.connect(self.show_sinhvien_phong)
        self.ui.btn_dichvu.clicked.connect(self.show_services)
        self.ui.btn_vexe.clicked.connect(self.show_ve_xe)
        self.ui.btn_khach.clicked.connect(self.show_khach_tham)

        # Sự kiện Trang Dịch vụ
        self.page_services.btn_filter_usage.clicked.connect(self.load_usage_by_date)
        self.page_services.cb_month.currentIndexChanged.connect(self.load_monthly_revenue)
        self.page_services.cb_year.currentIndexChanged.connect(self.load_monthly_revenue)

        # Sự kiện Trang Vé xe
        self.page_ve_xe.btn_confirm_reg.clicked.connect(self.register_vexe)
        self.page_ve_xe.btn_check_in.clicked.connect(self.handle_check_in)
        self.page_ve_xe.btn_check_out.clicked.connect(self.handle_check_out)

        # Sự kiện Trang Khách thăm
        self.page_khach.btn_search_visit.clicked.connect(self.load_visitor_data)
        if hasattr(self.page_khach, 'txt_search_visit'):
            self.page_khach.txt_search_visit.textChanged.connect(self.load_visitor_data)

        # Tìm kiếm thời gian thực (Search bar)
        if hasattr(self.page_services, 'txt_search_usage'):
            self.page_services.txt_search_usage.textChanged.connect(self.load_usage_by_date)
        if hasattr(self.page_sv_phong, 'txt_search_sv'):
            self.page_sv_phong.txt_search_sv.textChanged.connect(self.load_billing_data)

        # --- 5. LOAD DỮ LIỆU MẶC ĐỊNH KHI MỞ APP ---
        if hasattr(self, 'db'):
            self.load_nhac_nho()
            self.load_statistics()
            self.show_dashboard()

    def connect_db(self):
        """Kết nối tới cơ sở dữ liệu MySQL"""
        try:
            self.db = mysql.connector.connect(**self.db_config)
        except mysql.connector.Error as err:
            print(f"❌ Lỗi kết nối MySQL: {err}")

    # ================= Nhóm Hàm Điều Hướng (Navigation) =================

    def show_dashboard(self):
        """Chuyển sang trang Trang chủ"""
        self.ui.mainContent.setCurrentWidget(self.page_home)
        self.load_statistics()

    def show_sinhvien_phong(self):
        """Chuyển sang trang Sinh viên và Phòng"""
        self.ui.mainContent.setCurrentWidget(self.page_sv_phong)
        self.load_room_layout()
        self.load_billing_data()

    def show_services(self):
        """Chuyển sang trang Dịch vụ và Sử dụng"""
        self.ui.mainContent.setCurrentWidget(self.page_services)
        self.load_usage_by_date()
        self.load_monthly_revenue()

    def show_ve_xe(self):
        """Chuyển sang trang Vé xe và Quản lý ra vào"""
        self.ui.mainContent.setCurrentWidget(self.page_ve_xe)
        self.load_all_tickets()
        self.load_gate_history()

    def show_khach_tham(self):
        """Chuyển sang trang Khách thăm"""
        self.ui.mainContent.setCurrentWidget(self.page_khach)
        self.load_visitor_data()


    # ================= 1. Nhóm Tính Năng: TRANG CHỦ (DASHBOARD) =================

    def load_nhac_nho(self):
        """Hiển thị danh sách sinh viên có hợp đồng sắp hết hạn lên bảng thông báo"""
        cursor = self.db.cursor(buffered=True)
        cursor.execute("SELECT SV.MASV, SV.TENSV, HD.MAHOPDONG, HD.NGAYKETHUC FROM SINHVIEN SV JOIN HOPDONG HD ON SV.MASV = HD.MASV WHERE HD.TRANGTHAI = 'Sắp hết hạn' ORDER BY HD.NGAYKETHUC ASC")
        self.page_home.tableWidget.setRowCount(0)
        for r, data in enumerate(cursor.fetchall()):
            self.page_home.tableWidget.insertRow(r)
            for c, val in enumerate(data): self.page_home.tableWidget.setItem(r, c, QTableWidgetItem(str(val)))
        cursor.close()

    def load_statistics(self):
        """Cập nhật các con số thống kê tổng quát trên Dashboard"""
        cursor = self.db.cursor(buffered=True)
        cursor.execute("SELECT COUNT(*) FROM HOPDONG WHERE TRANGTHAI != 'Đã hết hạn'")
        self.page_home.label_sinhvien.setText(str(cursor.fetchone()[0]))
        cursor.execute("SELECT COUNT(*) FROM PHONG WHERE SOPHONG NOT IN (SELECT SOPHONG FROM HOPDONG WHERE TRANGTHAI != 'Đã hết hạn')")
        self.page_home.label_phong.setText(str(cursor.fetchone()[0]))
        cursor.execute("SELECT COUNT(*) FROM LUOTGUI WHERE GIORA IS NULL")
        self.page_home.label_phuongtien.setText(str(cursor.fetchone()[0]))
        cursor.execute("SELECT SUM(GIATHOIDIEMKY) FROM HOPDONG WHERE TRANGTHAI != 'Đã hết hạn'")
        self.page_home.label_doanhthu.setText(f"{int(cursor.fetchone()[0] or 0):,}")
        cursor.close()


    # ================= 2. Nhóm Tính Năng: SINH VIÊN VÀ PHÒNG =================

    def load_room_layout(self):
        """Tạo giao diện sơ đồ phòng bằng các Card màu (Xanh/Vàng/Đỏ) dựa trên mật độ SV"""
        try:
            container = self.page_sv_phong.scrollArea.widget()
            layout = container.layout() or QGridLayout(container)
            if container.layout() is None: container.setLayout(layout)
            while layout.count():
                item = layout.takeAt(0)
                if item.widget(): item.widget().deleteLater()
            cursor = self.db.cursor(buffered=True)
            query = "SELECT p.SOPHONG, COUNT(hd.MASV), p.SONGUOITOIDA FROM PHONG p LEFT JOIN HOPDONG hd ON p.SOPHONG = hd.SOPHONG AND hd.TRANGTHAI != 'Đã hết hạn' GROUP BY p.SOPHONG, p.SONGUOITOIDA ORDER BY p.SOPHONG ASC"
            cursor.execute(query)
            for i, (so_phong, count, max_p) in enumerate(cursor.fetchall()):
                card = QFrame()
                card.setFixedSize(130, 110)
                color = "#2ecc71" if count == 0 else ("#e74c3c" if count >= max_p else "#f1c40f")
                card.setStyleSheet(f"background-color: {color}; border-radius: 12px; border: 2px solid #fff;")
                v = QVBoxLayout(card)
                lbl_n = QLabel(f"Phòng {so_phong}"); lbl_n.setStyleSheet("color: white; font-weight: bold;")
                v.addWidget(lbl_n, alignment=Qt.AlignCenter)
                lbl_c = QLabel(f"Đang ở: {count}/{max_p}"); lbl_c.setStyleSheet("color: white;")
                v.addWidget(lbl_c, alignment=Qt.AlignCenter)
                layout.addWidget(card, i // 4, i % 4)
            cursor.close()
        except Exception as e: print(e)

    def load_billing_data(self, *args):
        """Tính toán tổng hóa đơn (Tiền phòng + Tiền dịch vụ) cho từng sinh viên"""
        search_text = self.page_sv_phong.txt_search_sv.text()
        cursor = self.db.cursor(buffered=True)
        query = """WITH RoomCount AS (SELECT SOPHONG, COUNT(*) as sl FROM HOPDONG WHERE TRANGTHAI != 'Đã hết hạn' GROUP BY SOPHONG),
                   ServiceTotal AS (SELECT MASV, SUM(SOLUONGMOIDICHVU * DONGIAHIENTAI) as tien_dv FROM SUDUNGDICHVU sd JOIN DICHVU dv ON sd.MADV = dv.MADV WHERE MONTH(sd.THOIDIEMSUDUNGDICHVU) = 3 AND YEAR(sd.THOIDIEMSUDUNGDICHVU) = 2026 GROUP BY MASV)
                   SELECT sv.MASV, sv.TENSV, sv.LOP, hd.SOPHONG, ROUND((p.GIAPHONGHIENTAI / rc.sl) + COALESCE(st.tien_dv, 0), 0)
                   FROM SINHVIEN sv JOIN HOPDONG hd ON sv.MASV = hd.MASV JOIN PHONG p ON hd.SOPHONG = p.SOPHONG JOIN RoomCount rc ON hd.SOPHONG = rc.SOPHONG LEFT JOIN ServiceTotal st ON sv.MASV = st.MASV
                   WHERE (sv.MASV LIKE %s OR sv.TENSV LIKE %s OR hd.SOPHONG LIKE %s) AND hd.TRANGTHAI != 'Đã hết hạn'"""
        try:
            p = f"%{search_text}%"
            cursor.execute(query, (p, p, p))
            table = self.page_sv_phong.table_sinhvien
            table.setRowCount(0)
            for r, r_d in enumerate(cursor.fetchall()):
                table.insertRow(r)
                for c, val in enumerate(r_d):
                    item = QTableWidgetItem(f"{int(val):,}" if c == 4 else str(val))
                    if c == 4: item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    table.setItem(r, c, item)
        except Exception as e: print(e)
        finally: cursor.close()


    # ================= 3. Nhóm Tính Năng: DỊCH VỤ VÀ SỬ DỤNG =================

    def setup_service_controls(self):
        """Thiết lập các ComboBox và DateEdit mặc định cho trang Dịch vụ"""
        self.page_services.cb_month.clear()
        self.page_services.cb_month.addItems([f"Tháng {i}" for i in range(1, 13)])
        self.page_services.cb_year.clear()
        self.page_services.cb_year.addItems(["2024", "2025", "2026"])
        now = datetime.datetime.now()
        self.page_services.cb_month.setCurrentIndex(now.month - 1)
        self.page_services.cb_year.setCurrentText(str(now.year))
        today = QDate.currentDate()
        self.page_services.date_start.setDate(QDate(today.year(), today.month(), 1))
        self.page_services.date_end.setDate(today)

    def load_usage_by_date(self, *args):
        """Lọc danh sách chi tiết sử dụng dịch vụ của SV theo khoảng thời gian"""
        d1 = self.page_services.date_start.date().toString("yyyy-MM-dd")
        d2 = self.page_services.date_end.date().toString("yyyy-MM-dd")
        search_text = self.page_services.txt_search_usage.text()
        cursor = self.db.cursor(buffered=True)
        query = """SELECT sv.MASV, sv.TENSV, dv.TENDV, sd.SOLUONGMOIDICHVU, 
                          sd.THOIDIEMSUDUNGDICHVU, (sd.SOLUONGMOIDICHVU * dv.DONGIAHIENTAI)
                   FROM SUDUNGDICHVU sd JOIN SINHVIEN sv ON sd.MASV = sv.MASV
                   JOIN DICHVU dv ON sd.MADV = dv.MADV
                   WHERE (sd.THOIDIEMSUDUNGDICHVU BETWEEN %s AND %s)
                   AND (sv.TENSV LIKE %s OR sv.MASV LIKE %s) ORDER BY sd.THOIDIEMSUDUNGDICHVU DESC"""
        try:
            p = f"%{search_text}%"
            cursor.execute(query, (d1, d2, p, p))
            rows = cursor.fetchall()
            table = self.page_services.table_usage
            table.setRowCount(0)
            for r_idx, r_data in enumerate(rows):
                table.insertRow(r_idx)
                for c_idx, val in enumerate(r_data):
                    item = QTableWidgetItem(f"{int(val):,}" if c_idx == 5 else str(val))
                    table.setItem(r_idx, c_idx, item)
        except Exception as e: print(e)
        finally: cursor.close()

    def load_monthly_revenue(self, *args):
        """Thống kê tổng doanh thu tháng (Gộp Dịch vụ và Tiền thuê phòng)"""
        month = self.page_services.cb_month.currentIndex() + 1
        year = self.page_services.cb_year.currentText()
        cursor = self.db.cursor(buffered=True)
        query = """
            SELECT dv.TENDV, COALESCE(SUM(sd.SOLUONGMOIDICHVU), 0), COALESCE(SUM(sd.SOLUONGMOIDICHVU * dv.DONGIAHIENTAI), 0)
            FROM DICHVU dv LEFT JOIN SUDUNGDICHVU sd ON dv.MADV = sd.MADV AND MONTH(sd.THOIDIEMSUDUNGDICHVU) = %s AND YEAR(sd.THOIDIEMSUDUNGDICHVU) = %s
            GROUP BY dv.TENDV
            UNION ALL
            SELECT 'Tiền thuê phòng (Tổng)', COUNT(*), COALESCE(SUM(GIATHOIDIEMKY), 0)
            FROM HOPDONG WHERE TRANGTHAI != 'Đã hết hạn'
        """
        try:
            cursor.execute(query, (month, year))
            rows = cursor.fetchall()
            table = self.page_services.table_revenue
            table.setRowCount(0)
            total_all = 0
            for r_idx, r_data in enumerate(rows):
                table.insertRow(r_idx)
                for c_idx, val in enumerate(r_data):
                    v_d = val if val is not None else 0
                    if c_idx == 2: total_all += float(v_d)
                    display_text = f"{int(v_d):,}" if c_idx >= 1 else str(v_d)
                    item = QTableWidgetItem(display_text)
                    if c_idx >= 1: item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    table.setItem(r_idx, c_idx, item)
            self.page_services.lbl_total_month.setText(f"TỔNG DOANH THU THÁNG: {int(total_all):,} VNĐ")
        except Exception as e: print(e)
        finally: cursor.close()


    # ================= 4. Nhóm Tính Năng: VÉ XE VÀ QUẢN LÝ RA VÀO =================

    def load_all_tickets(self):
        """Hiển thị danh sách 7 cột vé xe và tự động tính Trạng thái (Hết hạn/Hiệu lực)"""
        cursor = self.db.cursor(buffered=True)
        query = """
            SELECT dk.MADK, dk.MASV, s.TENSV, dk.BIENSOXE, dk.NGAYBATDAUDANGKI, dk.NGAYKETTHUCTHEXE, 
                   CASE WHEN CURDATE() > dk.NGAYKETTHUCTHEXE THEN 'Hết hạn' ELSE 'Hiệu lực' END as TRANGTHAI
            FROM DANGKIVEXE dk JOIN SINHVIEN s ON dk.MASV = s.MASV ORDER BY dk.MADK DESC
        """
        try:
            cursor.execute(query)
            rows = cursor.fetchall()
            table = self.page_ve_xe.table_all_tickets
            table.setRowCount(0)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            for r_idx, r_data in enumerate(rows):
                table.insertRow(r_idx)
                for c_idx, val in enumerate(r_data):
                    item = QTableWidgetItem(str(val))
                    if c_idx in [0, 1, 3, 4, 5, 6]: item.setTextAlignment(Qt.AlignCenter)
                    if c_idx == 6:
                        if val == 'Hiệu lực': item.setForeground(Qt.darkGreen)
                        else: item.setForeground(Qt.red)
                    table.setItem(r_idx, c_idx, item)
        except Exception as e: print(e)
        finally: cursor.close()

    def register_vexe(self):
        """Đăng ký thẻ xe mới cho sinh viên (Tối đa 2 xe/SV)"""
        masv = self.page_ve_xe.txt_masv_reg.text()
        bienso = self.page_ve_xe.txt_bienso_reg.text()
        if not masv or not bienso: return
        cursor = self.db.cursor(buffered=True)
        cursor.execute("SELECT COUNT(*) FROM DANGKIVEXE WHERE MASV = %s", (masv,))
        if cursor.fetchone()[0] >= 2:
            QMessageBox.warning(self, "Thông báo", "SV này đã đăng ký đủ 2 xe!")
            return
        try:
            cursor.execute("SELECT MAVEXE FROM VEXE LIMIT 1")
            ma_ve_loai = cursor.fetchone()[0] if cursor.rowcount > 0 else "VX01"
            query = "INSERT INTO DANGKIVEXE (NGAYBATDAUDANGKI, NGAYKETTHUCTHEXE, BIENSOXE, MASV, MAVEXE) VALUES (CURDATE(), DATE_ADD(CURDATE(), INTERVAL 1 MONTH), %s, %s, %s)"
            cursor.execute(query, (bienso, masv, ma_ve_loai))
            self.db.commit()
            self.load_all_tickets()
            QMessageBox.information(self, "Thành công", f"Đã đăng ký thẻ cho xe {bienso}")
        except Exception as e: QMessageBox.critical(self, "Lỗi", str(e))
        finally: cursor.close()

    def handle_check_in(self):
        """Xử lý cho xe vào bãi (Chỉ cho phép nếu vé còn hiệu lực)"""
        bienso = self.page_ve_xe.txt_bienso_gate.text()
        if not bienso: return
        cursor = self.db.cursor(buffered=True)
        cursor.execute("SELECT MADK FROM DANGKIVEXE WHERE BIENSOXE = %s AND CURDATE() <= NGAYKETTHUCTHEXE", (bienso,))
        res = cursor.fetchone()
        if not res:
            QMessageBox.warning(self, "Từ chối", "Xe chưa đăng ký hoặc vé hết hạn!")
            return
        try:
            cursor.execute("INSERT INTO LUOTGUI (MADK, GIOVAO) VALUES (%s, NOW())", (res[0],))
            self.db.commit()
            self.load_gate_history()
            self.page_ve_xe.txt_bienso_gate.clear()
        except Exception as e: print(e)
        finally: cursor.close()

    def handle_check_out(self):
        """Xử lý cho xe ra bãi (Miễn phí 2 lượt đầu, lượt thứ 3 tính 3000đ)"""
        bienso = self.page_ve_xe.txt_bienso_gate.text()
        if not bienso: return
        cursor = self.db.cursor(buffered=True)
        cursor.execute("SELECT MADK FROM DANGKIVEXE WHERE BIENSOXE = %s", (bienso,))
        res = cursor.fetchone()
        if not res: return
        madk = res[0]
        cursor.execute("SELECT COUNT(*) FROM LUOTGUI WHERE MADK = %s AND DATE(GIORA) = CURDATE()", (madk,))
        da_ra = cursor.fetchone()[0]
        phi = 0 if da_ra < 2 else 3000
        try:
            cursor.execute("UPDATE LUOTGUI SET GIORA = NOW(), TIENPHAT = %s WHERE MADK = %s AND GIORA IS NULL ORDER BY GIOVAO DESC LIMIT 1", (phi, madk))
            self.db.commit()
            self.load_gate_history()
            self.page_ve_xe.txt_bienso_gate.clear()
            if phi > 0: QMessageBox.information(self, "Thu phí", f"Lượt ra thứ {da_ra+1}: Thu {phi:,}đ")
        except Exception as e: print(e)
        finally: cursor.close()

    def load_gate_history(self):
        """Nạp danh sách lịch sử ra vào bãi xe gần nhất"""
        cursor = self.db.cursor(buffered=True)
        query = "SELECT dk.BIENSOXE, lg.GIOVAO, lg.GIORA, lg.TIENPHAT FROM LUOTGUI lg JOIN DANGKIVEXE dk ON lg.MADK = dk.MADK ORDER BY lg.GIOVAO DESC LIMIT 30"
        cursor.execute(query)
        rows = cursor.fetchall()
        table = self.page_ve_xe.table_gate_history
        table.setRowCount(0)
        for r_idx, r_data in enumerate(rows):
            table.insertRow(r_idx)
            for c_idx, val in enumerate(r_data):
                v = f"{int(val):,}" if c_idx == 3 and val is not None else str(val or "")
                table.setItem(r_idx, c_idx, QTableWidgetItem(v))
        cursor.close()


    # ================= 5. Nhóm Tính Năng: KHÁCH THĂM =================

    def load_visitor_data(self):
        """Thống kê danh sách khách thăm sinh viên và số lần họ đã đến thăm"""
        search_text = self.page_khach.txt_search_visit.text()
        cursor = self.db.cursor(buffered=True)
        query = """
            SELECT k.CMT, k.TEN, k.THAMSINHVIEN, s.TENSV, k.NGAYDENTHAM,
                (SELECT COUNT(*) FROM KHACH k2 WHERE k2.CMT = k.CMT AND k2.THAMSINHVIEN = k.THAMSINHVIEN) as so_lan
            FROM KHACH k JOIN SINHVIEN s ON k.THAMSINHVIEN = s.MASV
            WHERE k.TEN LIKE %s OR k.THAMSINHVIEN LIKE %s OR s.TENSV LIKE %s
            ORDER BY k.NGAYDENTHAM DESC
        """
        try:
            p = f"%{search_text}%"
            cursor.execute(query, (p, p, p))
            rows = cursor.fetchall()
            table = self.page_khach.table_visitors
            table.setRowCount(0)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            for r_idx, r_data in enumerate(rows):
                table.insertRow(r_idx)
                for c_idx, val in enumerate(r_data):
                    display_val = str(val)
                    if c_idx == 4 and val is not None:
                        display_val = val.strftime("%d/%m/%Y") if hasattr(val, 'strftime') else str(val)
                    item = QTableWidgetItem(display_val)
                    if c_idx in [0, 2, 4, 5]: item.setTextAlignment(Qt.AlignCenter)
                    table.setItem(r_idx, c_idx, item)
        except Exception as e: print(f"Lỗi Khách thăm: {e}")
        finally: cursor.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QuanLyTayGioi()
    window.show()
    sys.exit(app.exec_())