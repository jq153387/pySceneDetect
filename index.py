import cv2
import argparse
import json
from pathlib import Path
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
from docx import Document
from docx.shared import Inches

def extract_frames(video_path: Path, threshold: int, add_step_prefix: bool):
    """從影片中偵測場景、擷取畫面，並產生一個可編輯的 steps.json 模板。"""
    print(f"-- 模式: 擷取 ({video_path.name}) --")
    
    # 建立輸出資料夾
    output_dir = Path.cwd() / 'output_steps' / video_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"圖片將儲存至: {output_dir}")

    # 偵測場景
    video_manager = VideoManager([str(video_path)])
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=threshold))
    try:
        video_manager.start()
        scene_manager.detect_scenes(frame_source=video_manager, show_progress=True)
        scene_list = scene_manager.get_scene_list()
        video_manager.release()
        print(f"偵測到 {len(scene_list)} 個場景")
    except Exception as e:
        print(f"錯誤：處理影片時發生問題。 {e}")
        return

    if not scene_list:
        print("未偵測到任何場景。")
        return

    # 擷取圖片
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"錯誤：無法開啟影片檔案 '{video_path}'。")
        return

    print("開始擷取候選圖片...")
    generated_images = []
    for i, (start, end) in enumerate(scene_list, 1):
        frames_to_capture = {
            'start': start.get_frames(),
            'middle': start.get_frames() + (end.get_frames() - start.get_frames()) // 2,
        }
        # 只有當場景長度超過一個影格時才擷取結束畫面
        if end.get_frames() > start.get_frames() + 1:
            frames_to_capture['end'] = end.get_frames() - 1

        for name, frame_num in frames_to_capture.items():
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            if ret:
                img_path = output_dir / f'scene_{i:02d}_{name}.png'
                cv2.imwrite(str(img_path), frame)
                generated_images.append(img_path)

    cap.release()
    print(f"擷取完成，共產生 {len(generated_images)} 張候選圖片。")

    # 產生 steps.json 模板
    json_path = output_dir / 'steps.json'
    steps_data = {
        "main_title": f"{video_path.stem} 操作手冊",
        "steps": []
    }
    for idx, img_path in enumerate(generated_images, 1):
        title_prefix = f"步驟 {idx}: " if add_step_prefix else ""
        steps_data["steps"].append({
            "image": img_path.name,
            "title": title_prefix,
            "description": ""
        })
    
    with json_path.open('w', encoding='utf-8') as f:
        json.dump(steps_data, f, ensure_ascii=False, indent=2)
    
    print(f"設定檔模板已建立: {json_path}")
    print("下一步：請手動編輯 steps.json 和刪除不要的圖片，然後執行 'generate' 模式。")

def generate_manual(image_directory: Path, output_file: Path):
    """從一個資料夾的圖片和 steps.json 設定檔產生 Word 文件。"""
    print(f"-- 模式: 生成 ({image_directory.name}) --")

    json_path = image_directory / 'steps.json'
    
    # 如果找不到 steps.json，則退回舊版無腦生成模式
    if not json_path.exists():
        print(f"警告: 找不到 {json_path}，將退回舊版模式，僅根據圖片檔名生成。")
        image_paths = sorted(image_directory.glob('*.png'))
        if not image_paths:
            print("錯誤：在指定的資料夾中找不到任何 .png 圖片。")
            return
        main_title = f"{image_directory.name} 操作手冊"
        steps = [{"image": p.name, "title": f"步驟 {i}", "description": f"自動產生的步驟 {i}"} for i, p in enumerate(image_paths, 1)]
    else:
        print(f"找到設定檔: {json_path}")
        with json_path.open('r', encoding='utf-8') as f:
            config = json.load(f)
        main_title = config.get("main_title", "預設標題")
        steps = config.get("steps", [])

    print(f"找到 {len(steps)} 個步驟，開始生成 Word 文件...")

    # 如果未指定輸出檔名，則以資料夾名稱命名
    if output_file is None:
        output_file = image_directory.with_suffix('.docx')

    doc = Document()
    doc.add_heading(main_title, 0)

    for step_info in steps:
        image_name = step_info.get("image")
        if not image_name:
            continue
        
        image_path = image_directory / image_name
        
        # 檢查圖片是否存在
        if not image_path.exists():
            print(f"警告: 在 {json_path} 中指定的圖片 '{image_name}' 找不到，已跳過。")
            continue

        title = step_info.get("title", "無標題")
        description = step_info.get("description", "")
        
        doc.add_heading(title, level=1)
        with image_path.open('rb') as f:
            doc.add_picture(f, width=Inches(5.5))
        doc.add_paragraph(description)
        doc.add_page_break()

    doc.save(output_file)
    print(f"Word 文件已生成: {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='從影片自動生成操作手冊。')
    subparsers = parser.add_subparsers(dest='mode', required=True, help='執行模式: "extract" 或 "generate"')

    # 'extract' 模式的參數
    parser_extract = subparsers.add_parser('extract', help='從影片擷取候選圖片並產生設定檔模板。')
    parser_extract.add_argument('video_path', type=Path, help='要處理的影片檔案路徑。')
    parser_extract.add_argument('--threshold', type=int, default=15, help='場景偵測的敏感度 (預設: 15)，數值越低越敏感。')
    parser_extract.add_argument('--add-step-prefix', action='store_true', help='在步驟標題前加入 "步驟X:" 字樣。')

    # 'generate' 模式的參數
    parser_generate = subparsers.add_parser('generate', help='從圖片資料夾與 steps.json 生成手冊。')
    parser_generate.add_argument('image_directory', type=Path, help='包含圖片與 steps.json 的資料夾路徑。')
    parser_generate.add_argument('--output', type=Path, default=None, help='(可選) 指定輸出的 Word 檔名。')

    args = parser.parse_args()

    if args.mode == 'extract':
        extract_frames(args.video_path, args.threshold, args.add_step_prefix)
    elif args.mode == 'generate':
        generate_manual(args.image_directory, args.output)
