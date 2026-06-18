from ai2thor.controller import Controller
import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
import re

# ==========================================
# KHỞI TẠO VLM (CHẠY TRƯỚC KHI BẬT AI2-THOR)
# ==========================================
print("⏳ Đang tải VLM Planner vào VRAM GPU...")
# Bạn có thể dùng model_id = "vivo-ai/BlueLM-V-3B" hoặc "Qwen/Qwen2.5-1.5B-Instruct"
model_id = "Qwen/Qwen2.5-1.5B-Instruct" # Khuyên dùng Qwen cho khả năng suy luận logic text xuất sắc
tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    model_id, 
    trust_remote_code=True, 
    torch_dtype=torch.float16, 
    device_map="cuda"
).eval()

print("✅ VLM đã sẵn sàng!\n")

print("🚀 Đang khởi động AI2-THOR...")
controller = Controller(
    agentMode="default",
    scene="FloorPlan10", # Phòng bếp
    gridSize=0.25,
    visibilityDistance=2.0
)

# ==========================================
# 1. MÔ-ĐUN LẬP BẢN ĐỒ NGỮ NGHĨA (SEMANTIC MEMORY)
# ==========================================
semantic_memory = {}

def scan_room():
    print("\n🔄 [MÔ-ĐUN 1] ROBOT ĐANG QUÉT CĂN PHÒNG (360 độ)...")
    for _ in range(4): # Xoay 4 lần, mỗi lần 90 độ
        event = controller.step(action="RotateRight")
        current_rotation = int(event.metadata["agent"]["rotation"]["y"])
        
        # Lấy các vật thể tĩnh, to lớn làm "Cột mốc" (Landmarks)
        visible_objects = [
            obj['objectType'] for obj in event.metadata['objects'] 
            if obj['visible'] and obj['objectType'] in ['Fridge', 'Cabinet', 'CounterTop', 'StoveBurner', 'Table', 'Window', 'Sofa', 'Bed']
        ]
        
        # Ghi vào bộ nhớ: Hướng X độ -> Thấy những gì
        semantic_memory[current_rotation] = list(set(visible_objects))
        time.sleep(0.5)
        
    print("🧠 Bản đồ trí nhớ hiện tại:")
    for angle, objs in semantic_memory.items():
        print(f"   - Hướng {angle}°: {', '.join(objs) if objs else 'Trống'}")

# ==========================================
# 2. MÔ-ĐUN SUY LUẬN VLM THỰC TẾ (HIGH-LEVEL PLANNER)
# ==========================================
def call_vlm_for_planning(target_item):
    print(f"\n🧠 [MÔ-ĐUN 2] VLM ĐANG ĐỌC BẢN ĐỒ VÀ SUY LUẬN CÁCH TÌM '{target_item.upper()}'...")
    
    # 1. Ép dữ liệu từ bộ nhớ thành Text
    memory_text = "\n".join([f"- Góc {angle} độ: Thấy {', '.join(objs)}" for angle, objs in semantic_memory.items()])
    
    # 2. Xây dựng Prompt ép mô hình suy luận
    prompt = f"""Bạn là bộ não logic của một robot. Nhiệm vụ của bạn là tìm đồ vật: "{target_item}".
Dưới đây là bản đồ ghi chú các vật thể lớn trong phòng theo từng góc độ:
{memory_text}

Quy tắc suy luận:
1. Đồ vật "{target_item}" thường nằm ở đâu trong thực tế? (Ví dụ: Cốc thường ở trên bàn hoặc tủ bếp).
2. Đối chiếu với bản đồ để tìm xem vật thể lớn đó đang nằm ở góc bao nhiêu độ.
3. Cuối cùng, BẮT BUỘC phải chốt lại bằng câu: "Góc cần đi: [X]", với X là con số độ.

Hãy suy luận từng bước ngắn gọn:"""

    # 3. Gọi model sinh văn bản
    inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
    with torch.no_grad():
        outputs = model.generate(**inputs, max_new_tokens=100, temperature=0.1) # Nhiệt độ thấp để AI trả lời logic, bớt bay bổng
    
    response = tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
    
    print("\n" + "="*40)
    print("🤖 LLM SUY LUẬN:")
    print(response.strip())
    print("="*40 + "\n")
    
    # 4. Trích xuất con số từ câu trả lời của AI bằng Regex
    # Tìm kiếm chuỗi có dạng "Góc cần đi: 90" hoặc tương tự
    match = re.search(r'Góc cần đi:?\s*\[?(\d+)\]?', response, re.IGNORECASE)
    
    if match:
        chosen_angle = int(match.group(1))
        print(f"🎯 Đã trích xuất thành công góc mục tiêu: {chosen_angle}°")
    else:
        print("⚠️ VLM không đưa ra kết luận rõ ràng, fallback về góc 0° để khám phá thêm.")
        chosen_angle = 0
        
    return chosen_angle

# ==========================================
# 3. MÔ-ĐUN ĐIỀU CHỈNH CHUYỂN ĐỘNG (LOW-LEVEL CONTROLLER)
# ==========================================
def navigate_to_angle(target_angle):
    print(f"\n⚙️ [MÔ-ĐUN 3] BỘ ĐIỀU KHIỂN CHẠY: Xoay robot về hướng {target_angle}°...")
    
    current_angle = int(controller.last_event.metadata["agent"]["rotation"]["y"])
    
    # Tính số lần cần rẽ phải (mỗi lần 90 độ)
    turns_needed = ((target_angle - current_angle) % 360) // 90
    
    for _ in range(turns_needed):
        controller.step(action="RotateRight")
        print("   -> Xoay phải 90°")
        time.sleep(0.5)
        
    print("   -> Đã hướng mặt về đúng góc. Bắt đầu tiến tới trước!")
    for _ in range(3): # Đi thẳng 3 bước tới khu vực đó
        controller.step(action="MoveAhead")
        print("   -> Bước tới")
        time.sleep(0.5)

# ==========================================
# CHẠY LUỒNG CHÍNH ĐỂ TEST DEMO
# ==========================================
scan_room() # Robot quét phòng để lập bản đồ
target = "Cup" # Người dùng ra lệnh tìm cái Cốc
target_angle = call_vlm_for_planning(target) # VLM đọc bản đồ và quyết định hướng
navigate_to_angle(target_angle) # Code tự động đi tới hướng đó

# Kiểm tra xem có thấy cái cốc không
final_objects = [obj['objectType'] for obj in controller.last_event.metadata['objects'] if obj['visible']]
if target in final_objects:
    print(f"\n🎉 THÀNH CÔNG! Đã tìm thấy {target} trong tầm nhìn.")
else:
    print(f"\n⚠️ Đã đến khu vực mục tiêu, nhưng {target} có thể bị che khuất, cần tiến hành tìm kiếm cục bộ (nhìn lên/xuống).")

controller.stop()