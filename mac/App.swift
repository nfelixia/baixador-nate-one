// Janela nativa do Downloads da Mari: liga o servidor local e mostra as telas.
import Cocoa
import WebKit

final class App: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate {
    var janela: NSWindow!
    var web: WKWebView!
    var servidor: Process?
    var abriu = false
    var resto = ""

    func applicationDidFinishLaunching(_ n: Notification) {
        menu()
        let c = WKWebViewConfiguration()
        c.mediaTypesRequiringUserActionForPlayback = []
        c.websiteDataStore = .nonPersistent()
        if #available(macOS 12.3, *) { c.preferences.isElementFullscreenEnabled = true }
        web = WKWebView(frame: NSRect(x: 0, y: 0, width: 1360, height: 900), configuration: c)
        web.navigationDelegate = self
        web.uiDelegate = self
        janela = NSWindow(contentRect: web.frame, styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        janela.title = "Downloads da Mari"
        janela.minSize = NSSize(width: 480, height: 560)
        janela.backgroundColor = NSColor(red: 0.07, green: 0.067, blue: 0.067, alpha: 1)
        janela.isReleasedWhenClosed = false
        janela.contentView = web
        janela.center()
        janela.setFrameAutosaveName("principal")
        janela.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        ligar()
        DispatchQueue.main.asyncAfter(deadline: .now() + 45) { if !self.abriu { self.falha("O programa demorou demais para ligar.") } }
    }

    func ligar() {
        let r = Bundle.main.resourceURL!
        #if arch(arm64)
        let py = r.appendingPathComponent("python-arm64/bin/python3.12")
        #else
        let py = r.appendingPathComponent("python-x86_64/bin/python3.12")
        #endif
        let p = Process(), saida = Pipe()
        p.executableURL = py
        p.arguments = ["-s", r.appendingPathComponent("app/servidor.py").path]
        p.currentDirectoryURL = r.appendingPathComponent("app")
        var e = ProcessInfo.processInfo.environment
        e["PYTHONDONTWRITEBYTECODE"] = "1"
        for k in ["PYTHONPATH", "PYTHONHOME"] { e.removeValue(forKey: k) }
        p.environment = e
        p.standardOutput = saida
        p.standardInput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        saida.fileHandleForReading.readabilityHandler = { h in
            let d = h.availableData
            if d.isEmpty { h.readabilityHandler = nil; return }
            DispatchQueue.main.async { self.leu(String(decoding: d, as: UTF8.self)) }
        }
        do { try p.run(); servidor = p } catch { falha("Não consegui ligar o programa: \(error.localizedDescription)") }
    }

    func leu(_ t: String) {
        resto += t
        guard !abriu, let i = resto.range(of: "ABRIR "), let f = resto.range(of: "\n", range: i.upperBound..<resto.endIndex),
              let u = URL(string: String(resto[i.upperBound..<f.lowerBound])), u.host == "127.0.0.1" else { return }
        abriu = true
        web.load(URLRequest(url: u))
        if let i = CommandLine.arguments.firstIndex(of: "--foto"), CommandLine.arguments.count > i + 1 { foto(CommandLine.arguments[i + 1]) }
    }

    // usado só pelo teste automático: guarda uma imagem da tela e fecha
    func foto(_ caminho: String) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 6) {
            self.web.takeSnapshot(with: nil) { im, _ in
                if let t = im?.tiffRepresentation, let b = NSBitmapImageRep(data: t), let png = b.representation(using: .png, properties: [:]) {
                    try? png.write(to: URL(fileURLWithPath: caminho))
                }
                NSApp.terminate(nil)
            }
        }
    }

    func falha(_ t: String) {
        let a = NSAlert()
        a.messageText = "Downloads da Mari"
        a.informativeText = t + "\nFeche, abra de novo e, se continuar, instale outra vez."
        a.runModal()
        NSApp.terminate(nil)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }
    func applicationSupportsSecureRestorableState(_ app: NSApplication) -> Bool { true }

    // a janela principal só mostra o programa; qualquer outro endereço vai para o navegador
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler d: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url, a.targetFrame?.isMainFrame ?? false else { return d(.allow) }
        if u.host == "127.0.0.1" { return d(.allow) }
        externo(u); d(.cancel)
    }
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url { externo(u) }
        return nil
    }
    func externo(_ u: URL) { if u.scheme == "https" || u.scheme == "http" { NSWorkspace.shared.open(u) } }

    func menu() {
        let m = NSMenu()
        func sub(_ t: String, _ its: [(String, Selector, String)]) {
            let i = NSMenuItem(), s = NSMenu(title: t)
            for (n, a, k) in its { s.addItem(withTitle: n, action: a, keyEquivalent: k) }
            i.submenu = s; m.addItem(i)
        }
        sub("Downloads da Mari", [("Sobre o Downloads da Mari", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), ""),
                         ("Ocultar", #selector(NSApplication.hide(_:)), "h"), ("Encerrar", #selector(NSApplication.terminate(_:)), "q")])
        sub("Editar", [("Desfazer", Selector(("undo:")), "z"), ("Recortar", #selector(NSText.cut(_:)), "x"), ("Copiar", #selector(NSText.copy(_:)), "c"),
                       ("Colar", #selector(NSText.paste(_:)), "v"), ("Selecionar Tudo", #selector(NSText.selectAll(_:)), "a")])
        sub("Janela", [("Minimizar", #selector(NSWindow.performMiniaturize(_:)), "m"), ("Fechar", #selector(NSWindow.performClose(_:)), "w")])
        NSApp.mainMenu = m
    }
}

@main struct Inicio {
    static let app = App()
    static func main() {
        NSApplication.shared.setActivationPolicy(.regular)
        NSApplication.shared.delegate = app
        NSApplication.shared.run()
    }
}
