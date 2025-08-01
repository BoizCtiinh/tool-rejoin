import os
import time
import psutil
import webbrowser

# --- CẤU HÌNH ---
place_id = "2753915549"
roblox_url = f"roblox://placeId={place_id}"
check_interval = 180  # 3 phút

# Thư mục lưu file executor_check và Autoexec Lua
check_dir = "/storage/emulated/0/Codex/Workspace"
autoexec_dir = "/storage/emulated/0/Codex/Autoexec"
lua_filename = "check_executor.lua"

# Nội dung file Lua bạn cung cấp (giữ nguyên định dạng)
lua_content = '''local RunService = game:GetService("RunService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")

local os_time = os.time()
getgenv().StopUpdate = false

-- Tạo GUI hiển thị FPS
local screenGui = Instance.new("ScreenGui")
local textLabel = Instance.new("TextLabel")

screenGui.Parent = game.CoreGui
screenGui.DisplayOrder = 100000000000000000

textLabel.Parent = screenGui
textLabel.Size = UDim2.new(0, 300, 0, 50)
textLabel.Position = UDim2.new(0, 10, 0, 10)
textLabel.Font = Enum.Font.FredokaOne
textLabel.TextScaled = true
textLabel.BackgroundTransparency = 1
textLabel.TextStrokeTransparency = 0

-- Hàm đổi màu chữ (cầu vồng)
local function rainbowColor()
    local hue = 0
    while true do
        hue = (hue + 0.01) % 1
        textLabel.TextColor3 = Color3.fromHSV(hue, 1, 1)
        RunService.RenderStepped:Wait()
    end
end

-- Hiển thị FPS
local frameCount = 0
local lastUpdate = tick()

RunService.RenderStepped:Connect(function()
    frameCount = frameCount + 1
    local now = tick()

    if now - lastUpdate >= 1 then
        local fps = frameCount / (now - lastUpdate)
        frameCount = 0
        lastUpdate = now

        textLabel.Text = string.format("FPS: %d", math.floor(fps))
    end
end)

spawn(rainbowColor)

-- Ghi trạng thái executor vào file
local function writeExecutorStatus(status)
    local username = Players.LocalPlayer and Players.LocalPlayer.Name or "unknown"
    local timestamp = os.time()
    pcall(function() 
        writefile("executor_check_" .. username .. ".txt", status .. ":" .. timestamp)
    end)
end

-- Ghi "disconnected" khi mất kết nối
GuiService.ErrorMessageChanged:Connect(function()
    local Code = GuiService:GetErrorCode().Value
    if Code >= Enum.ConnectionError.DisconnectErrors.Value then
        getgenv().StopUpdate = true
        writeExecutorStatus("disconnected")
    end
end)

-- Đợi game load xong
repeat wait() until game.JobId and Players.LocalPlayer

writeExecutorStatus("working")

-- Cập nhật trạng thái mỗi giây
while wait(1) do
    if not getgenv().StopUpdate and Players.LocalPlayer and Players.LocalPlayer:FindFirstChild("PlayerScripts") then 
        writeExecutorStatus("working")
    end
end
'''

# --- Tìm file executor_check_*.txt ---
def find_check_file():
    if not os.path.exists(check_dir):
        print(f"[ERROR] Không tìm thấy thư mục: {check_dir}")
        return None
    for filename in os.listdir(check_dir):
        if filename.startswith("executor_check_") and filename.endswith(".txt"):
            return os.path.join(check_dir, filename)
    return None

# --- Kiểm tra Roblox có đang chạy không ---
def is_roblox_running():
    for proc in psutil.process_iter(['name']):
        if proc.info['name'] and 'RobloxPlayerBeta' in proc.info['name']:
            return True
    return False

# --- Tắt Roblox ---
def kill_roblox():
    for proc in psutil.process_iter(['pid', 'name']):
        if proc.info['name'] and 'RobloxPlayerBeta' in proc.info['name']:
            print("[INFO] Đã tắt Roblox.")
            proc.kill()

# --- Join lại Roblox ---
def join_roblox():
    print("[INFO] Đang mở lại Roblox...")
    webbrowser.open(roblox_url)

# --- Đọc nội dung file ---
def read_status(file_path):
    try:
        with open(file_path, "r") as f:
            return f.read().strip()
    except Exception as e:
        print(f"[ERROR] Không thể đọc file: {file_path} - {e}")
        return None

# --- Tạo file Lua ---
def create_lua_file():
    try:
        if not os.path.exists(autoexec_dir):
            os.makedirs(autoexec_dir)
            print(f"[INFO] Đã tạo thư mục: {autoexec_dir}")
        lua_path = os.path.join(autoexec_dir, lua_filename)
        with open(lua_path, "w", encoding="utf-8") as f:
            f.write(lua_content)
        print(f"[INFO] Đã tạo file Lua tại: {lua_path}")
    except Exception as e:
        print(f"[ERROR] Lỗi khi tạo file Lua: {e}")

# --- Chương trình chính ---
def main():
    print("🔧 Tool đang khởi động, vui lòng đợi...")
    create_lua_file()
    time.sleep(5)

    check_file = find_check_file()
    if not check_file:
        print("[ERROR] Không tìm thấy file executor_check_*.txt trong thư mục Codex/Workspace!")
        return

    print(f"[INFO] Đã tìm thấy file: {check_file}")
    join_roblox()

    while True:
        time.sleep(check_interval)
        status = read_status(check_file)

        if status is None:
            print(f"[WARN] Không đọc được file {check_file}.")
            continue

        if status.startswith("working:"):
            print(f"[OK] Roblox đang hoạt động. ({status})")
        elif status.startswith("disconnected:"):
            print(f"[WARN] Roblox bị disconnect! ({status})")
            kill_roblox()
            time.sleep(3)
            join_roblox()
        else:
            print(f"[WARN] Nội dung không hợp lệ trong file: {status}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[EXIT] Tool đã dừng lại bằng Ctrl + C.")
