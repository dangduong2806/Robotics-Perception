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


## 18/06/2026

- **Technical Decisions**: 
  - Hoàn thành **First MVP** với mô hình **YOLOv8**, hệ thống hoạt động ổn định và đạt hiệu năng mong muốn.
  - Quyết định tiến hành **refactor kiến trúc mã nguồn** theo hướng **Polymorphism (Đa hình)** nhằm chuẩn bị cho việc tích hợp các mô hình **Vision-Language Model (VLM)** thông qua **Hugging Face API**.
  - Toàn bộ kế hoạch nâng cấp được chia thành **07 Pull Requests (PRs)** độc lập nhằm:
    - Tuân thủ quy trình **Git Flow**.
    - Giảm xung đột khi làm việc nhóm.
    - Tăng khả năng review và kiểm thử từng thành phần riêng biệt.

- **Task assignments**:


- **Brainstorming**:
  - **Cloud API Trade-off Discussion**:
    - Nhóm đã thảo luận về nhược điểm khi sử dụng Cloud API:
      - Robot trong môi trường AI2-THOR phải chờ phản hồi từ server.
      - Độ trễ mạng có thể làm giảm FPS và tạo cảm giác chuyển động không liên tục.
      - Hiệu năng phụ thuộc vào tốc độ mạng và tải của máy chủ.
  - **Final Decision**:
    - Chấp nhận đánh đổi về độ trễ để chứng minh khả năng tích hợp **Open-Source AI Services**.
    - Tập trung thể hiện năng lực triển khai **Zero-Shot Perception** thông qua VLM.
    - Bổ sung hệ thống ghi log thời gian inference để cung cấp bằng chứng thực nghiệm cho giám khảo trong quá trình đánh giá dự án.

- **Important bugs**:
  - **Hugging Face Cold Start**:
    - Mô hình trên Hugging Face có thể rơi vào trạng thái "Cold Start" sau thời gian không sử dụng.
    - Request đầu tiên có thể mất nhiều thời gian hoặc gây timeout.