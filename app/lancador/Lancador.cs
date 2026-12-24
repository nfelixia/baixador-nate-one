// Abre o Baixador NATE ONE sem janela preta. Compilado com o csc.exe do Windows.
using System; using System.Diagnostics; using System.IO; using System.Collections.Generic; using System.Windows.Forms;
static class Lancador {
  [STAThread] static void Main() {
    string app = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "app");
    if (!File.Exists(Path.Combine(app, "servidor.py"))) { Aviso("A pasta \"app\" precisa ficar ao lado deste programa."); return; }
    var c = new List<string>();
    string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    c.Add(Path.Combine(local, @"Programs\Python\Python312\pythonw.exe"));
    foreach (string p in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';'))
      if (p.Trim() != "" && p.IndexOf("WindowsApps", StringComparison.OrdinalIgnoreCase) < 0) try { c.Add(Path.Combine(p.Trim().Trim('"'), "pythonw.exe")); } catch (ArgumentException) { }
    foreach (string py in c) if (File.Exists(py)) {
      try { Process.Start(new ProcessStartInfo(py, "servidor.py") { WorkingDirectory = app, UseShellExecute = false }); return; }
      catch (Exception e) { Aviso("Não consegui abrir: " + e.Message); return; }
    }
    Aviso("Não encontrei o Python 3.12 neste computador. Instale pelo site python.org e abra de novo.");
  }
  static void Aviso(string t) { MessageBox.Show(t, "Baixador NATE ONE", MessageBoxButtons.OK, MessageBoxIcon.Warning); }
}
