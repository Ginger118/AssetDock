using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
using System.Windows.Forms;
using System.IO.Compression;
using System.Security.Cryptography;

[assembly: AssemblyTitle("造物簿 AssetDock")]
[assembly: AssemblyProduct("AssetDock")]
[assembly: AssemblyVersion("0.5.0.0")]
[assembly: AssemblyFileVersion("0.5.0.0")]

internal static class Entry {
    static string DirectoryForApp() {
#if PORTABLE
        using (var data = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
        using (var sha = SHA256.Create()) {
            string tag = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").Substring(0,24);
            string parent = Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"), "AssetDock", "Portable");
            string ready = Path.Combine(parent, tag);
            if (Directory.Exists(ready)) return ready;
            string temporary = Path.Combine(parent, "unpack-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temporary);
            try {
                data.Position=0;
                using(var archive=new ZipArchive(data, ZipArchiveMode.Read)) {
                    archive.ExtractToDirectory(temporary);
                }
                try { Directory.Move(Path.Combine(temporary, "AssetDock"), ready); }
                catch (IOException) { if(!Directory.Exists(ready)) throw; }
            } finally {
                if (Directory.Exists(temporary) && Directory.GetFileSystemEntries(temporary).Length==0)
                    Directory.Delete(temporary);
            }
            return ready;
        }
#else
        return AppDomain.CurrentDomain.BaseDirectory;
#endif
    }
    [STAThread]
    static int Main() {
        bool test = Environment.GetEnvironmentVariable("ASSETDOCK_TEST_READY")=="1";
        try {
            var root=DirectoryForApp();
            var exe=Path.Combine(root,"AssetDock.exe");
            if (!File.Exists(exe))
                throw new FileNotFoundException("缺少运行环境。请先完整解压 ZIP 或重新安装。\n"+root);
            var start=new ProcessStartInfo(exe);
            start.UseShellExecute=false;
            start.WorkingDirectory=root;
            start.CreateNoWindow=true;
            using (var process=Process.Start(start)) {
                process.WaitForExit();
                return process.ExitCode;
            }
        } catch(Exception ex) {
            if (!test) MessageBox.Show(ex.Message,"造物簿未能启动",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
