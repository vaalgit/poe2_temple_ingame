// 神廟浮窗的安裝檔。用 Windows 內建的 C# 編譯器（.NET Framework 4）編譯，見 build.py。
//   temple-overlay-setup.exe                 安裝（或蓋過舊版）
//   temple-overlay-setup.exe /update /dir:…  App 按「立即更新」時用，不問問題
//   uninstall.exe                            移除（跟著 App 一起裝進資料夾）
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

static class Setup
{
    const string Name = "神廟浮窗";
    const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\TempleOverlay";
    // 自動測試用：視窗名稱不同，而且不碰桌面、開始功能表和登錄檔
    static readonly string Test = Environment.GetEnvironmentVariable("TEMPLE_OVERLAY_TEST") ?? "";
    static readonly string Version = Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
    static bool quiet;

    [STAThread]
    static int Main(string[] args)
    {
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        string dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "temple-overlay");
        bool update = false;
        bool remove = Assembly.GetExecutingAssembly().GetManifestResourceInfo("payload.zip") == null;
        bool moved = false;
        foreach (string arg in args)
        {
            if (arg == "/update") update = true;
            else if (arg == "/quiet") quiet = true;
            else if (arg == "/moved") moved = true;
            else if (arg.StartsWith("/dir:")) dir = Path.GetFullPath(arg.Substring(5));
        }
        // 目前資料夾如果在安裝位置裡面，等一下會搬不動
        Directory.SetCurrentDirectory(Path.GetTempPath());
        try
        {
            if (remove) return Remove(moved ? dir : AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\'), moved);
            if (!update && !quiet && MessageBox.Show("要安裝" + Name + " " + Version + " 嗎？\n\n會裝在：\n" + dir, Name, MessageBoxButtons.OKCancel, MessageBoxIcon.Information) != DialogResult.OK)
                return 1;
            return WithProgress(update ? "更新中…" : "安裝中…", delegate { Install(dir, update); });
        }
        catch (Exception error)
        {
            Say((remove ? "移除" : update ? "更新" : "安裝") + "沒有成功：\n" + error.Message);
            return 2;
        }
    }

    static void Say(string text)
    {
        if (quiet) Console.Error.WriteLine(text);
        else MessageBox.Show(text, Name, MessageBoxButtons.OK, MessageBoxIcon.Information);
    }

    static int WithProgress(string text, Action work)
    {
        Exception failed = null;
        if (quiet) { work(); return 0; }
        using (Form form = new Form())
        {
            form.Text = Name; form.FormBorderStyle = FormBorderStyle.FixedDialog; form.ControlBox = false;
            form.StartPosition = FormStartPosition.CenterScreen; form.ClientSize = new Size(360, 96); form.TopMost = true;
            form.Font = new Font("Microsoft JhengHei UI", 11);
            form.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            Label label = new Label(); label.Text = Name + " " + Version + " " + text; label.SetBounds(18, 16, 324, 28);
            ProgressBar bar = new ProgressBar(); bar.Style = ProgressBarStyle.Marquee; bar.SetBounds(18, 52, 324, 18);
            form.Controls.Add(label); form.Controls.Add(bar);
            form.Shown += delegate
            {
                Thread worker = new Thread(delegate()
                {
                    try { work(); } catch (Exception error) { failed = error; }
                    form.BeginInvoke(new Action(form.Close));
                });
                worker.SetApartmentState(ApartmentState.STA);
                worker.Start();
            };
            Application.Run(form);
        }
        if (failed != null) throw new Exception(failed.Message, failed);
        return 0;
    }

    // ---- 安裝和更新 ----
    static void Install(string dir, bool update)
    {
        CheckOurs(dir);
        string fresh = dir + ".new", old = dir + ".old";
        Delete(fresh); Delete(old);
        Directory.CreateDirectory(Path.GetDirectoryName(dir));
        using (Stream payload = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
        using (ZipArchive zip = new ZipArchive(payload, ZipArchiveMode.Read))
            zip.ExtractToDirectory(fresh);
        bool had = Directory.Exists(dir);
        try
        {
            CloseRunning(dir);
            if (had) Move(dir, old);
            try
            {
                Move(fresh, dir);
                if (had && File.Exists(Path.Combine(old, "settings.json")))
                    File.Copy(Path.Combine(old, "settings.json"), Path.Combine(dir, "settings.json"), true);
            }
            catch
            {
                if (had) { Delete(dir); Move(old, dir); }
                throw;
            }
        }
        catch
        {
            Delete(fresh);
            if (had && update) Start(dir, "");  // 換不了就繼續用舊版
            throw;
        }
        Delete(old);
        if (Test == "")
        {
            if (!update)
            {
                Shortcut(Environment.SpecialFolder.DesktopDirectory, dir);
                Shortcut(Environment.SpecialFolder.Programs, dir);
            }
            Register(dir);
        }
        Start(dir, update ? " --updated" : "");
    }

    // 只動自己裝的資料夾：裡面有別的東西，或是開發用的原始碼，都不碰
    static void CheckOurs(string dir)
    {
        if (!Directory.Exists(dir) || Directory.GetFileSystemEntries(dir).Length == 0) return;
        if (!File.Exists(Path.Combine(dir, "run.pyw")) || !Directory.Exists(Path.Combine(dir, "python")) || Directory.Exists(Path.Combine(dir, ".git")))
            throw new Exception("這個資料夾裡有別的東西，不能動它：\n" + dir);
    }

    static void Start(string dir, string more)
    {
        ProcessStartInfo info = new ProcessStartInfo(Path.Combine(dir, "python", "pythonw.exe"), "-X utf8 \"" + Path.Combine(dir, "run.pyw") + "\"" + more);
        info.WorkingDirectory = dir; info.UseShellExecute = false;
        Process.Start(info);
    }

    static List<Process> Running(string dir)
    {
        List<Process> found = new List<Process>();
        foreach (Process process in Process.GetProcesses())
        {
            if (!process.ProcessName.StartsWith("python", StringComparison.OrdinalIgnoreCase)) continue;
            try { if (process.MainModule.FileName.StartsWith(dir + "\\", StringComparison.OrdinalIgnoreCase)) found.Add(process); }
            catch (Exception) { }  // 剛好結束，或不是自己的程式
        }
        return found;
    }

    static void CloseRunning(string dir)
    {
        HashSet<int> ids = new HashSet<int>();
        foreach (Process process in Running(dir)) ids.Add(process.Id);
        if (ids.Count == 0) return;
        EnumWindows(delegate(IntPtr window, IntPtr unused)
        {
            uint owner; GetWindowThreadProcessId(window, out owner);
            StringBuilder kind = new StringBuilder(128); GetClassName(window, kind, kind.Capacity);
            if (ids.Contains((int)owner) && kind.ToString() == "TempleOverlay" + Test) PostMessage(window, 0x0010, IntPtr.Zero, IntPtr.Zero);
            return true;
        }, IntPtr.Zero);
        for (int i = 0; i < 60 && Running(dir).Count > 0; i++) Thread.Sleep(200);
        foreach (Process process in Running(dir)) try { process.Kill(); process.WaitForExit(3000); } catch (Exception) { }
    }

    // 防毒軟體常會短暫鎖住剛寫好的檔案，所以多試幾次
    static void Move(string from, string to)
    {
        for (int i = 0; ; i++)
            try { Directory.Move(from, to); return; }
            catch (Exception error)
            {
                if (i >= 40 || !(error is IOException || error is UnauthorizedAccessException)) throw new Exception("檔案被別的程式佔用。關掉開著這個資料夾的視窗再試一次：\n" + from, error);
                Thread.Sleep(250);
            }
    }

    static void Delete(string dir)
    {
        for (int i = 0; i < 12 && Directory.Exists(dir); i++)
            try { Directory.Delete(dir, true); } catch (Exception) { Thread.Sleep(250); }
    }

    // ---- 移除 ----
    static int Remove(string dir, bool moved)
    {
        if (!moved)
        {
            if (!File.Exists(Path.Combine(dir, "run.pyw"))) throw new Exception("找不到已安裝的" + Name + "。");
            if (!quiet && MessageBox.Show("要移除" + Name + "嗎？設定也會一起刪掉。", Name, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return 1;
            // 自己就在要刪的資料夾裡，所以先換到暫存資料夾執行
            string copy = Path.Combine(Path.GetTempPath(), "temple-overlay-uninstall.exe");
            File.Copy(Application.ExecutablePath, copy, true);
            Process.Start(copy, "/moved " + (quiet ? "/quiet " : "") + "\"/dir:" + dir + "\"");
            return 0;
        }
        Thread.Sleep(500);
        CheckOurs(dir);
        CloseRunning(dir);
        Delete(dir);
        if (Directory.Exists(dir)) throw new Exception("有檔案還在使用中，刪不乾淨：\n" + dir);
        if (Test == "")
        {
            foreach (Environment.SpecialFolder place in new[] { Environment.SpecialFolder.DesktopDirectory, Environment.SpecialFolder.Programs })
                File.Delete(Path.Combine(Environment.GetFolderPath(place), Name + ".lnk"));
            Registry.CurrentUser.DeleteSubKeyTree(UninstallKey, false);
        }
        Say(Name + "已經移除。");
        return 0;
    }

    static void Register(string dir)
    {
        using (RegistryKey key = Registry.CurrentUser.CreateSubKey(UninstallKey))
        {
            key.SetValue("DisplayName", Name);
            key.SetValue("DisplayVersion", Version);
            key.SetValue("Publisher", "vaalgit");
            key.SetValue("DisplayIcon", Path.Combine(dir, "web", "icon.ico"));
            key.SetValue("InstallLocation", dir);
            key.SetValue("UninstallString", "\"" + Path.Combine(dir, "uninstall.exe") + "\"");
            key.SetValue("URLInfoAbout", "https://github.com/vaalgit/poe2_temple_ingame");
            key.SetValue("EstimatedSize", 57000, RegistryValueKind.DWord);
            key.SetValue("NoModify", 1, RegistryValueKind.DWord);
            key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
    }

    static void Shortcut(Environment.SpecialFolder place, string dir)
    {
        IShellLinkW link = (IShellLinkW)new ShellLink();
        link.SetPath(Path.Combine(dir, "python", "pythonw.exe"));
        link.SetArguments("-X utf8 \"" + Path.Combine(dir, "run.pyw") + "\"");
        link.SetWorkingDirectory(dir);
        link.SetIconLocation(Path.Combine(dir, "web", "icon.ico"), 0);
        link.SetDescription(Name);
        ((IPersistFile)link).Save(Path.Combine(Environment.GetFolderPath(place), Name + ".lnk"), true);
    }

    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    class ShellLink { }

    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
    interface IShellLinkW
    {
        void GetPath(IntPtr file, int size, IntPtr data, uint flags);
        void GetIDList(out IntPtr list);
        void SetIDList(IntPtr list);
        void GetDescription(IntPtr text, int size);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string text);
        void GetWorkingDirectory(IntPtr text, int size);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string text);
        void GetArguments(IntPtr text, int size);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string text);
        void GetHotkey(out short key);
        void SetHotkey(short key);
        void GetShowCmd(out int show);
        void SetShowCmd(int show);
        void GetIconLocation(IntPtr text, int size, out int index);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string text, int index);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string text, uint reserved);
        void Resolve(IntPtr window, uint flags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string text);
    }

    delegate bool WindowVisitor(IntPtr window, IntPtr data);
    [DllImport("user32.dll")] static extern bool EnumWindows(WindowVisitor visit, IntPtr data);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr window, StringBuilder text, int size);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr window, uint message, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
}
