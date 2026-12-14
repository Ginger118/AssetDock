using System;
using System.Drawing;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("造物簿")]
[assembly: AssemblyProduct("AssetDock")]
[assembly: AssemblyVersion("0.5.0.0")]
[assembly: AssemblyFileVersion("0.5.0.0")]

sealed class Desktop : Form {
    readonly WebView2 view = new WebView2();
    readonly NotifyIcon tray = new NotifyIcon();
    readonly ContextMenuStrip menu = new ContextMenuStrip();
    readonly ToolStripMenuItem toggle = new ToolStripMenuItem("启动采集");
    readonly ToolStripMenuItem taskbar = new ToolStripMenuItem("在任务栏显示");
    readonly ToolStripMenuItem display = new ToolStripMenuItem("隐藏到托盘");
    readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Data = Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"AssetDock");
    static readonly bool Test = Environment.GetEnvironmentVariable("ASSETDOCK_TEST_READY")=="1";
    Process backend;
    bool closing, loaded, expanded;
    string origin;
    readonly string compact = Path.Combine(Data,"compact-sidebar");
    readonly string hiddenTask = Path.Combine(Data,"hide-taskbar");

    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("shell32.dll", CharSet=CharSet.Unicode)] static extern int SetCurrentProcessExplicitAppUserModelID(string id);
    static void SetFlag(string name,bool on) {
        if (on) File.WriteAllText(name,"1");
        else if (File.Exists(name)) File.Delete(name);
    }
    [STAThread] static int Main() {
        SetProcessDPIAware();
        SetCurrentProcessExplicitAppUserModelID("AssetDock.Desktop");
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        string key;
        using (var hash=SHA256.Create())
            key="Local\\AssetDock-"+BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(Data))).Substring(0,23);
        bool first;
        using(var wake=new EventWaitHandle(false,EventResetMode.AutoReset,key,out first)){
            if (!first) {wake.Set();return 0;}
            try{
                Directory.CreateDirectory(Data);
                using(var form=new Desktop()){
                    var timer=new System.Windows.Forms.Timer{Interval=350};
                    timer.Tick+=(s,e)=>{if(wake.WaitOne(0))form.Restore(true);};
                    timer.Start();
                    Application.Run(form);
                    timer.Dispose();
                }
            }catch(Exception e){Fail(e);}
        }
        return Environment.ExitCode;
    }
    static void Fail(Exception error){
        Environment.ExitCode=1;
        if(Test) File.WriteAllText(Path.Combine(Data,"desktop-error.txt"),error.ToString());
        else MessageBox.Show("请检查应用文件及 Microsoft Edge WebView2 运行时是否完整。\n"+error.Message,
                "造物簿启动异常",MessageBoxButtons.OK,MessageBoxIcon.Error);
    }
    Desktop(){
        Text="造物簿  ·  AssetDock";
        FormBorderStyle=FormBorderStyle.None;
        Padding=new Padding(4);
        BackColor=Color.FromArgb(247,248,251);
        MinimumSize=new Size(900,620);
        var area=Screen.PrimaryScreen.WorkingArea;
        Size=new Size(Math.Min(1410,area.Width-48),Math.Min(970,area.Height-48));
        StartPosition=FormStartPosition.CenterScreen;
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        tray.Icon=Icon;
        tray.Text="造物簿 · 正在启动";
        tray.DoubleClick+=(s,e)=>Restore(true);
        display.Click+=(s,e)=>{if(Visible && WindowState!=FormWindowState.Minimized)Hide();else Restore(true);};
        toggle.Enabled=false;
        toggle.Click+=(s,e)=>RunScript("toggle");
        taskbar.Checked=!File.Exists(hiddenTask);
        ShowInTaskbar=taskbar.Checked;
        taskbar.Click+=(s,e)=>{
            taskbar.Checked=!taskbar.Checked;
            ShowInTaskbar=taskbar.Checked;
            SetFlag(hiddenTask,!taskbar.Checked);
        };
        menu.Items.Add(display);
        menu.Items.Add(toggle);
        menu.Items.Add(taskbar);
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("完全退出",null,(s,e)=>Close());
        menu.Opening+=(s,e)=>display.Text=Visible&&WindowState!=FormWindowState.Minimized?"隐藏到托盘":"显示造物簿";
        tray.ContextMenuStrip=menu;
        tray.Visible=true;
        view.Dock=DockStyle.Fill;
        Controls.Add(view);
        Resize+=(s,e)=>{
            if(WindowState==FormWindowState.Minimized){if(!ShowInTaskbar)Hide();return;}
            bool full=WindowState==FormWindowState.Maximized;
            if(full!=expanded){
                expanded=full;
                Padding=new Padding(full?0:4);
                RunScript(full?"maximized":"normal");
            }
        };
        Shown+=Launch;
        FormClosing+=Shutdown;
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x84 && WindowState==FormWindowState.Normal){
            Point p=PointToClient(Cursor.Position);
            bool l=p.X<4, r=p.X>=ClientSize.Width-4, t=p.Y<4, b=p.Y>=ClientSize.Height-4;
            int hit=t?(l?13:r?14:12):b?(l?16:r?17:15):l?10:r?11:0;
            if(hit!=0){m.Result=(IntPtr)hit;return;}
        }
        if(m.Msg==0x112 && ((int)m.WParam & 0xfff0)==0xf030) SetWorkArea();
        base.WndProc(ref m);
    }
    void SetWorkArea(){
        var screen=Screen.FromHandle(Handle);
        var area=screen.WorkingArea;
        area.Offset(-screen.Bounds.X,-screen.Bounds.Y);
        MaximizedBounds=area;
    }
    void Restore(bool opening=false){
        if (closing) return;
        Show();
        if(WindowState==FormWindowState.Minimized)WindowState=expanded?FormWindowState.Maximized:FormWindowState.Normal;
        BringToFront();
        Activate();
        if(opening)RunScript("reopen");
    }
    async void RunScript(string name){
        if(loaded && !closing)await view.CoreWebView2.ExecuteScriptAsync("window.desktopAction('"+name+"')");
    }
    async void Launch(object sender,EventArgs a){
        try {
            var info=new ProcessStartInfo(Path.Combine(root,"runtime","python.exe"),
                "-B -X utf8 -u \""+Path.Combine(root,"app.py")+"\" --desktop"+(Test?" --no-browser":""));
            info.WorkingDirectory=root;
            info.UseShellExecute=false;
            info.CreateNoWindow=true;
            info.RedirectStandardInput=true;
            info.RedirectStandardOutput=true;
            info.RedirectStandardError=true;
            backend=Process.Start(info);
            backend.BeginErrorReadLine();
            string url=await backend.StandardOutput.ReadLineAsync();
            if(closing)return;
            Uri address;
            if(!Uri.TryCreate(url,UriKind.Absolute,out address)||address.Host!="127.0.0.1"||address.Scheme!="http")
                throw new Exception("本机索引未能启动。");
            origin=address.GetLeftPart(UriPartial.Authority);
            var watch=new System.Windows.Forms.Timer{Interval=550};
            watch.Tick+=(s,e)=>{
                if(!closing && backend.HasExited){
                    watch.Stop();
                    if(!Test)Fail(new Exception("本机服务已结束，请重新打开造物簿。"));
                    Close();
                }
            };
            watch.Start();
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Data,"Window"),null);
            if(closing)return;
            await view.EnsureCoreWebView2Async(env);
            if(closing)return;
            var core=view.CoreWebView2;
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.IsZoomControlEnabled=true;
            core.Settings.IsNonClientRegionSupportEnabled=true;
            core.NavigationStarting+=(s,e)=>{if(!e.Uri.StartsWith(origin+"/",StringComparison.Ordinal))e.Cancel=true;};
            core.NewWindowRequested+=(s,e)=>e.Handled=true;
            core.WebMessageReceived+=Receive;
            core.Navigate(url);
        }catch(Exception e){if(!closing){Fail(e);Close();}}
    }
    void Receive(object sender,CoreWebView2WebMessageReceivedEventArgs e){
        if(closing||!e.Source.StartsWith(origin+"/",StringComparison.Ordinal))return;
        string m=e.TryGetWebMessageAsString();
        if(m=="hide"){Hide();return;}
        if(m=="minimize"){WindowState=FormWindowState.Minimized;return;}
        if(m=="maximize"){
            SetWorkArea();
            WindowState=expanded?FormWindowState.Normal:FormWindowState.Maximized;
            return;
        }
        if(m=="quit"){BeginInvoke((Action)Close);return;}
        if(m=="collapsed"||m=="expanded"){SetFlag(compact,m=="collapsed");return;}
        if(m!="paused"&&m!="running"&&m!="demo")return;
        toggle.Enabled=m!="demo";
        toggle.Text=m=="running"?"停止采集":"启动采集";
        tray.Text="造物簿 · "+(m=="demo"?"示例库":m=="running"?"采集开启":"采集已停止");
        if(!loaded){
            loaded=true;
            if(expanded)RunScript("maximized");
            if(File.Exists(compact))RunScript("compact");
            if(Test)CheckWindow();
        }
    }
    async System.Threading.Tasks.Task CheckCaption(string command,FormWindowState state){
        await view.CoreWebView2.ExecuteScriptAsync("document.querySelector('#top [data-act="+command+"]').click()");
        for(int i=0;i<35 && WindowState!=state;i++) await System.Threading.Tasks.Task.Delay(80);
        if(WindowState!=state)throw new Exception("窗口操作失败 "+command);
    }
    async void CheckWindow(){
        try{
            var engine=view.CoreWebView2;
            string ok=await engine.ExecuteScriptAsync("!!document.querySelector('#top .caption [data-act=quit]') && !!document.querySelector('.kn.root')");
            if(ok!="true")throw new Exception("未载入主界面");
            if(!toggle.Enabled){
                string popup=await engine.ExecuteScriptAsync("!document.querySelector('#flowerPopup').hidden && S.revisit.cards.length===6");
                if(popup!="true")throw new Exception("朝花夕拾启动提醒未显示");
                await engine.ExecuteScriptAsync("document.querySelector('#flowerPopup [data-act=flowerToday]').click()");
                if(await engine.ExecuteScriptAsync("document.querySelectorAll('.flowerCard').length")!="3")
                    throw new Exception("每日推荐数错误");
                await engine.ExecuteScriptAsync("document.querySelector('.nav[data-arg=home]').click()");
                Hide();
                Restore(true);
                if(await engine.ExecuteScriptAsync("!document.querySelector('#flowerPopup').hidden")!="true")
                    throw new Exception("唤回提醒未显示");
            }
            if(FormBorderStyle!=FormBorderStyle.None)throw new Exception("系统标题栏仍可见");
            await CheckCaption("maximize",FormWindowState.Maximized);
            await CheckCaption("maximize",FormWindowState.Normal);
            await CheckCaption("minimize",FormWindowState.Minimized);
            Restore();
            await engine.ExecuteScriptAsync("document.querySelector('[data-act=collapse]').click()");
            if(await engine.ExecuteScriptAsync("document.body.classList.contains('compact')")!="true")
                throw new Exception("侧栏收起失败");
            await engine.ExecuteScriptAsync("document.querySelector('[data-act=collapse]').click()");
            display.PerformClick();
            if(Visible||!tray.Visible)throw new Exception("托盘隐藏失败");
            Restore();
            if(!Visible)throw new Exception("托盘唤回失败");
            taskbar.PerformClick();
            if(ShowInTaskbar)throw new Exception("任务栏隐藏失败");
            taskbar.PerformClick();
            if(!ShowInTaskbar)throw new Exception("任务栏恢复失败");
            if(toggle.Enabled){
                toggle.PerformClick();
                for(int i=0;i<80&&toggle.Text!="启动采集";i++)await System.Threading.Tasks.Task.Delay(100);
                if(toggle.Text!="启动采集")throw new Exception("停止采集失败");
                toggle.PerformClick();
                for(int i=0;i<80&&toggle.Text!="停止采集";i++)await System.Threading.Tasks.Task.Delay(100);
                if(toggle.Text!="停止采集")throw new Exception("恢复采集失败");
            }
            File.WriteAllText(Path.Combine(Data,"native-ready.txt"),"ready");
        }catch(Exception ex){Fail(ex);Close();}
    }
    void Shutdown(object sender,FormClosingEventArgs a){
        closing=true;
        tray.Visible=false;
        tray.Dispose();
        menu.Dispose();
        view.Dispose();
        if(backend!=null){
            try{
                if(!backend.HasExited){
                    backend.StandardInput.WriteLine("quit");
                    backend.StandardInput.Close();
                    if(!backend.WaitForExit(5500))backend.Kill();
                }
            }catch(InvalidOperationException){}catch(IOException){}
            backend.Dispose();
        }
    }
}
