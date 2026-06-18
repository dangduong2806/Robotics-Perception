# Worklog — Cohort 2

## 15/06/2026

- **Technical decisions**: 
  - Lựa chọn trình mô phỏng (simulation) là **AI2-THOR** vì tính tiện dụng, dễ dàng tương tác vật lý và đã có sẵn nhiều môi trường 3D phong phú để phục vụ việc demo nhanh chóng cho MVP.
- **Task assignments**:
  - **Huy**: Xây dựng nền tảng và tích hợp môi trường giả lập AI2-THOR (Bước 1: `src/env/ai2thor_env.py`).
  - **Dat**: Thực hiện pull code mới từ repo, lập kế hoạch thiết kế và chuẩn bị cấu trúc cho các bước tiếp theo trong MVP bao gồm: Perception (YoloDetector), Agent (RuleBasedAgent), và Pipeline (PipelineRunner).
- **Brainstorming**:
  - Đã xem xét phương án mô phỏng trong nhà (indoor) và ngoài trời (outdoor).
  - Quyết định: Trước mắt sẽ thực hiện mô phỏng trong nhà trước do AI2-THOR đã cung cấp sẵn tài nguyên và môi trường này rất hoàn thiện. Trong tương lai, nếu có thể và cần thiết, nhóm sẽ phát triển mở rộng lên tất cả các loại địa hình ngoài trời.
- **Important bugs**: 
  - Chưa gặp lỗi quan trọng nào ở giai đoạn này.
