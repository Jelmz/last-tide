// The launcher's window: the shore at dusk, the name with the tide rising in it as the update comes in, and one thing to press once the game is up to date.
// Everything is drawn here, with the menu's own art and fonts, which are packed into the .exe.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Automation.Peers;
using System.Windows.Automation.Provider;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace LastTide
{
	static class Paint
	{
		public static readonly Color Ink = Hex(0x070914), Bone = Hex(0xfff3df), Dim = Hex(0xc9bda6), Brass = Hex(0xd6a85c), Gold = Hex(0xffd27a), Blood = Hex(0xb3202f), Hot = Hex(0xe23c38), Tell = Hex(0xffb3a4);
		public static Color Hex(int c, double a = 1) { return Color.FromArgb((byte)(a * 255), (byte)(c >> 16), (byte)(c >> 8), (byte)c); }
		public static Color Mix(Color a, Color b, double k) { return Color.FromArgb((byte)(a.A + (b.A - a.A) * k), (byte)(a.R + (b.R - a.R) * k), (byte)(a.G + (b.G - a.G) * k), (byte)(a.B + (b.B - a.B) * k)); }
		public static Color Fade(Color c, double a) { return Color.FromArgb((byte)(255 * Math.Max(0, Math.Min(1, a))), c.R, c.G, c.B); }
		public static Brush Solid(Color c) { var b = new SolidColorBrush(c); b.Freeze(); return b; }
		public static double Ease(double t) { t = Math.Max(0, Math.Min(1, t)); return t * t * (3 - 2 * t); }
		static readonly Dictionary<string, BitmapSource> pics = new Dictionary<string, BitmapSource>();
		public static byte[] Bytes(string name) { using (var s = typeof(Paint).Assembly.GetManifestResourceStream(name)) { if (s == null) return null; var b = new byte[s.Length]; int at = 0, n; while (at < b.Length && (n = s.Read(b, at, b.Length - at)) > 0) at += n; return b; } }
		public static BitmapSource Pic(string name)
		{
			BitmapSource p; if (pics.TryGetValue(name, out p)) return p; var i = new BitmapImage(); i.BeginInit(); i.CacheOption = BitmapCacheOption.OnLoad; i.CreateOptions = BitmapCreateOptions.IgnoreColorProfile; i.StreamSource = new MemoryStream(Bytes(name)); i.EndInit(); i.Freeze(); return pics[name] = i;
		}
		public static Typeface Title, Body, Bold;
		// Windows only reads a font from a file, so they are laid out next to the downloads.
		public static void Fonts(string home)
		{
			Func<string, string, FontWeight, Typeface> load = (file, family, weight) =>
			{
				try { var d = Path.Combine(home, "Fonts"); Directory.CreateDirectory(d); var f = Path.Combine(d, file); var b = Bytes(file); if (!File.Exists(f) || new FileInfo(f).Length != b.Length) File.WriteAllBytes(f, b); return new Typeface(new FontFamily(new Uri(d.Replace('\\', '/') + "/"), "./#" + family + ", Segoe UI"), FontStyles.Normal, weight, FontStretches.Normal); }
				catch (Exception) { return new Typeface(new FontFamily("Segoe UI"), FontStyles.Normal, weight, FontStretches.Normal); }
			};
			Title = load("title.ttf", "Grenze Gotisch", FontWeights.Medium); Body = load("body.ttf", "Alegreya Sans Medium, ./#Alegreya Sans", FontWeights.Medium); Bold = load("bold.ttf", "Alegreya Sans", FontWeights.Bold);
		}
		public static FormattedText Text(string s, Typeface f, double size, Color c, double wide = 0, int lines = 0)
		{
			var t = new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, f, size, Solid(c), 1.5); if (wide > 0) { t.MaxTextWidth = wide; t.Trimming = TextTrimming.CharacterEllipsis; } if (lines > 0) t.MaxLineCount = lines; return t;
		}
		public static void Say(DrawingContext d, string s, Typeface f, double size, Color c, Point at, double wide = 0, int lines = 0, TextAlignment way = TextAlignment.Left)
		{
			if (string.IsNullOrEmpty(s)) return; var a = Text(s, f, size, Hex(0x04050c, .8 * c.A / 255.0), wide, lines); var b = Text(s, f, size, c, wide, lines); a.TextAlignment = b.TextAlignment = way; d.DrawText(a, at + new Vector(0, Math.Max(1.2, size * .05))); d.DrawText(b, at);
		}
		public static Geometry Shape(params Point[] p) { var g = new StreamGeometry(); using (var c = g.Open()) { c.BeginFigure(p[0], true, true); c.PolyLineTo(p.Skip(1).ToList(), true, false); } g.Freeze(); return g; }
		// One stroke of the brush, in any colour: the picture only says where there is paint.
		public static void Stroke(DrawingContext d, string pic, Rect r, Color c, bool back = false) { if (back) d.PushTransform(new ScaleTransform(-1, 1, r.X + r.Width / 2, 0)); var m = new ImageBrush(Pic(pic)) { Stretch = Stretch.Fill }; m.Freeze(); d.PushOpacityMask(m); d.DrawRectangle(Solid(c), null, r); d.Pop(); if (back) d.Pop(); }
	}

	// Something to press, drawn like the menu's own.
	sealed class Press : FrameworkElement
	{
		public string Text; public double Size = 20; public int Kind; public Action Do; public double K; bool down; // Kind: 0 = a word, 1 = the red stroke, 2 = a framed button, 3 = a sign in the corner
		public Press(string text, int kind, double w, double h, double size, Action a) { Text = text; Kind = kind; Width = w; Height = h; Size = size; Do = a; Focusable = true; FocusVisualStyle = null; Cursor = Cursors.Hand; AutomationProperties.SetName(this, text == "x" ? "Close" : text == "_" ? "Minimise" : text); HorizontalAlignment = HorizontalAlignment.Left; VerticalAlignment = VerticalAlignment.Top; }
		public void Step(double dt) { var to = IsMouseOver || (IsKeyboardFocused && Kind != 1) ? 1 : 0; if (K != to) { K = K < to ? Math.Min(to, K + dt * 7) : Math.Max(to, K - dt * 5); InvalidateVisual(); } }
		protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e) { down = true; CaptureMouse(); e.Handled = true; }
		protected override void OnMouseLeftButtonUp(MouseButtonEventArgs e) { var hit = down && IsMouseOver; down = false; ReleaseMouseCapture(); e.Handled = true; if (hit && Do != null) Do(); }
		protected override void OnKeyDown(KeyEventArgs e) { if ((e.Key == Key.Enter || e.Key == Key.Space) && !e.IsRepeat && Do != null) { e.Handled = true; Do(); } else base.OnKeyDown(e); }
		protected override void OnGotKeyboardFocus(KeyboardFocusChangedEventArgs e) { InvalidateVisual(); } protected override void OnLostKeyboardFocus(KeyboardFocusChangedEventArgs e) { InvalidateVisual(); }
		protected override AutomationPeer OnCreateAutomationPeer() { return new Peer(this); }
		sealed class Peer : FrameworkElementAutomationPeer, IInvokeProvider { public Peer(Press p) : base(p) { } protected override AutomationControlType GetAutomationControlTypeCore() { return AutomationControlType.Button; } public override object GetPattern(PatternInterface i) { return i == PatternInterface.Invoke ? this : base.GetPattern(i); } public void Invoke() { var p = (Press)Owner; p.Dispatcher.BeginInvoke(p.Do); } }
		protected override void OnRender(DrawingContext d)
		{
			double w = Width, h = Height, k = Paint.Ease(K); d.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, w, h));
			if (Kind == 1)
			{
				Paint.Stroke(d, "stroke.png", new Rect(-92 - 22 * k, -12, w + 92 + 66 + 22 * k, h + 24), Paint.Mix(Paint.Blood, Paint.Hot, k), true); /* off the edge of the window, the way the menu does it */ var t = Paint.Text(Text, Paint.Title, Size, Colors.White); Paint.Say(d, Text, Paint.Title, Size, Paint.Mix(Paint.Hex(0xfff6e6), Colors.White, k), new Point((w - t.Width) / 2 + 5 * k, (h - t.Height) / 2 - Size * .03));
			}
			else if (Kind == 2)
			{
				var s = h * .1; var g = Paint.Shape(new Point(s, 0), new Point(w, 0), new Point(w - s, h), new Point(0, h)); d.DrawGeometry(Paint.Solid(Paint.Mix(Paint.Hex(0x11162a, .94), Paint.Hex(0x2a3352), k)), new Pen(Paint.Solid(Paint.Mix(Paint.Brass, Paint.Gold, k)), 1.4), g); var t = Paint.Text(Text, Paint.Bold, Size, Colors.White); Paint.Say(d, Text, Paint.Bold, Size, Paint.Bone, new Point((w - t.Width) / 2, (h - t.Height) / 2));
			}
			else if (Kind == 3)
			{
				if (k > 0) d.DrawRectangle(Paint.Solid(Text == "x" ? Paint.Fade(Paint.Blood, .9 * k) : Paint.Hex(0xffffff, .12 * k)), null, new Rect(0, 0, w, h)); var p = new Pen(Paint.Solid(Paint.Mix(Paint.Dim, Colors.White, k)), 1.6) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round }; double x = w / 2, y = h / 2, r = 5.5;
				if (Text == "x") { d.DrawLine(p, new Point(x - r, y - r), new Point(x + r, y + r)); d.DrawLine(p, new Point(x + r, y - r), new Point(x - r, y + r)); } else d.DrawLine(p, new Point(x - r, y + 3), new Point(x + r, y + 3));
			}
			else { var t = Paint.Text(Text, Paint.Body, Size, Colors.White); Paint.Say(d, Text, Paint.Body, Size, Paint.Mix(Paint.Dim, Colors.White, k), new Point(0, (h - t.Height) / 2)); if (k > 0) d.DrawRectangle(Paint.Solid(Paint.Fade(Paint.Brass, k)), null, new Rect(0, (h + t.Height) / 2 - 1, t.Width * k, 1.2)); }
		}
	}

	// Everything that moves: the shore, leaves and embers, the name, the news and how far the update is.
	sealed class Scene : FrameworkElement
	{
		public const double W = 1120, H = 630;
		public double Clock, Age, Shown, Alarm, Ready, Going; // Shown: the bar, following the truth smoothly
		public string Head = "", More = "", Tale = "", News = "", NewsHead = "";
		static double Any(int i) { var x = Math.Sin(i * 127.1 + 11.7) * 43758.5453; return x - Math.Floor(x); }
		protected override void OnRender(DrawingContext d)
		{
			var all = new Rect(0, 0, W, H); d.PushClip(new RectangleGeometry(all)); var back = Paint.Pic("back.jpg"); double wide = W * 1.03, high = wide * back.PixelHeight / back.PixelWidth, sway = Math.Sin(Clock * .11) * .5 + .5; if (high < H) { wide *= H / high; high = H; }
			d.DrawImage(back, new Rect(-(wide - W) * sway, -(high - H) * .55, wide, high));
			d.DrawRectangle(Slope(new Point(0, 0), new Point(1, 0), Paint.Fade(Paint.Ink, .93), Paint.Fade(Paint.Ink, 0)), null, new Rect(0, 0, W * .60, H)); d.DrawRectangle(Slope(new Point(0, 1), new Point(0, 0), Paint.Fade(Paint.Ink, .96), Paint.Fade(Paint.Ink, 0)), null, new Rect(0, H * .5, W, H * .5)); d.DrawRectangle(Slope(new Point(0, 0), new Point(0, 1), Paint.Fade(Paint.Ink, .55), Paint.Fade(Paint.Ink, 0)), null, new Rect(0, 0, W, 90));
			Drift(d); Logo(d, new Point(34, 22), 330);
			Paint.Say(d, "Four against four. One life each.\nThe sea takes the rest.", Paint.Body, 17, Paint.Dim, new Point(56, 262)); double y = 324;
			if (News != "") { Paint.Say(d, NewsHead, Paint.Bold, 16, Paint.Gold, new Point(56, y)); Paint.Say(d, News, Paint.Body, 16, Paint.Bone, new Point(56, y + 23), 300, 7); } // no wider: the fighters start there
			// How far it is
			double x = 56, bw = 640, by = 556, bh = 14, s = 5; var head = Alarm > 0 ? Paint.Tell : Paint.Bone; Paint.Say(d, Head, Paint.Title, 30, head, new Point(x, by - 48));
			d.DrawGeometry(Paint.Solid(Paint.Hex(0x0c1124, .92)), new Pen(Paint.Solid(Paint.Hex(0x7a6238)), 1.3), Paint.Shape(new Point(x + s, by), new Point(x + bw + s, by), new Point(x + bw - s, by + bh), new Point(x - s, by + bh)));
			double f = Math.Max(0, Math.Min(1, Shown)) * bw; if (f > 1)
			{
				var g = new StreamGeometry(); using (var c = g.Open()) { c.BeginFigure(new Point(x + s - 1, by + 2), true, true); double e = x + f; for (int i = 0; i <= 6; i++) { double q = i / 6.0; c.LineTo(new Point(Math.Min(x + bw, e) + s - 2 - q * s * 2 + (f < bw - 6 ? Math.Sin(Clock * 5 + q * 5) * 1.6 : 0), by + 2 + q * (bh - 4)), true, false); } c.LineTo(new Point(x - s + 2, by + bh - 2), true, false); } g.Freeze();
				d.DrawGeometry(Slope(new Point(0, 0), new Point(0, 1), Paint.Mix(Paint.Hex(0x55d6dc), Paint.Gold, Paint.Ease(Ready)), Paint.Mix(Paint.Hex(0x125f8a), Paint.Hex(0xb97a2c), Paint.Ease(Ready))), null, g);
				if (Ready <= 0) { d.PushClip(g); var gleam = (Clock * 170) % (bw + 260) - 130 + x; d.DrawRectangle(Glow(Paint.Hex(0xffffff, .5)), null, new Rect(gleam, by, 120, bh)); d.Pop(); }
			}
			Paint.Say(d, More, Paint.Body, 16, Paint.Dim, new Point(x, by + 22), 660, 2);
			Paint.Say(d, Tale, Paint.Body, 16, Paint.Dim, new Point(784, by + 22), 280, 1, TextAlignment.Center);
			if (Going > 0) d.DrawRectangle(Paint.Solid(Paint.Fade(Paint.Ink, Going)), null, all);
			d.DrawRectangle(null, new Pen(Paint.Solid(Paint.Hex(0xd6a85c, .75)), 1.5), new Rect(.75, .75, W - 1.5, H - 1.5)); d.Pop();
		}
		static Brush Slope(Point a, Point b, Color p, Color q) { var g = new LinearGradientBrush(p, q, a, b); g.Freeze(); return g; }
		static Brush Glow(Color c) { var g = new LinearGradientBrush { StartPoint = new Point(0, 0), EndPoint = new Point(1, 0) }; g.GradientStops.Add(new GradientStop(Paint.Fade(c, 0), 0)); g.GradientStops.Add(new GradientStop(c, .5)); g.GradientStops.Add(new GradientStop(Paint.Fade(c, 0), 1)); g.Freeze(); return g; }
		// The tide stands low in the letters at first and rises with the update.
		void Logo(DrawingContext d, Point at, double w)
		{
			double h = w * 740 / 980, e = Paint.Ease(Age / .8), sea = h * (.95 - .265 * Math.Max(0, Math.Min(1, Shown)) - .012 * Math.Sin(Clock * .42)), big = w * .012; const int n = 60; var line = new Point[n + 1]; var foam = new Point[n + 1];
			for (int i = 0; i <= n; i++) { double q = i * 980.0 / n, y = sea + big * Math.Sin(q / 92 - Clock * 1.25) + big * .45 * Math.Sin(q / 37 + Clock * 1.9); line[i] = new Point(at.X + w * i / n, at.Y + y); foam[i] = new Point(line[i].X, line[i].Y + w * .0085 + w * .005 * Math.Sin(q / 51 - Clock * 2.3)); }
			var box = new Rect(at.X, at.Y, w, h); d.PushOpacity(e); Point tl = box.TopLeft, tr = box.TopRight, bl = box.BottomLeft, br = box.BottomRight;
			d.PushClip(Paint.Shape(new[] { tl }.Concat(line).Concat(new[] { tr }).ToArray())); d.DrawImage(Paint.Pic("logo.png"), box); d.Pop();
			d.PushClip(Paint.Shape(new[] { bl }.Concat(line).Concat(new[] { br }).ToArray())); d.DrawImage(Paint.Pic("logo_wet.png"), box); d.Pop();
			d.PushClip(Paint.Shape(line.Concat(foam.Reverse()).ToArray())); d.DrawImage(Paint.Pic("logo_foam.png"), box); d.Pop(); d.Pop();
		}
		void Drift(DrawingContext d)
		{
			double k = W / 1920, seen = Paint.Ease(Age / 1.2);
			for (int i = 0; i < 22; i++) { double s = Any(i + 1), q = Any(i + 40), u = (Any(i + 80) + Clock * (.012 + .012 * s)) % 1, x = W * .62 + (Math.Sin(Clock * (.2 + .2 * q) + i) * 40 + (q - .7) * 1728) * k, y = (1000 - u * (420 + 420 * s)) * k, f = Math.Sin(u * Math.PI) * (.55 + .45 * Math.Sin(Clock * (3 + 4 * s) + i * 2.4)) * seen; d.DrawEllipse(Paint.Solid(Paint.Hex(0xff7a30, .10 * f)), null, new Point(x, y), 3 + 2 * s, 3 + 2 * s); d.DrawEllipse(Paint.Solid(Paint.Hex(0xffb050, .8 * f)), null, new Point(x, y), .8 + .9 * s, .8 + .9 * s); }
			var tones = new[] { 0xc0281f, 0x8e1a22, 0xe0552c };
			for (int i = 0; i < 17; i++)
			{
				double s = Any(i + 200), q = Any(i + 240), u = (Any(i + 280) + Clock * (.022 + .020 * s)) % 1, r = (7 + 11 * s * s) * k * 1.25, x = W * 1.04 - u * W * 1.16, y = (-40 + q * 520 + u * (330 + 260 * s) + Math.Sin(Clock * (.7 + s) + i) * 26) * k, a = Clock * (.5 + .9 * q) + i * 1.7, flat = Math.Cos(Clock * (1.1 + 1.3 * s) + i * 2.1), al = Math.Min(1, Math.Sin(u * Math.PI) * 3) * seen;
				Vector p = new Vector(Math.Cos(a), Math.Sin(a)) * r, o = new Vector(-Math.Sin(a), Math.Cos(a)) * r * (.12 + .34 * Math.Abs(flat)); var c = new Point(x, y); d.DrawGeometry(Paint.Solid(Paint.Fade(Paint.Mix(Paint.Hex(tones[i % 3]), Paint.Hex(0xffa060), Math.Max(0, flat) * .3), .95 * al)), null, Paint.Shape(c + p, c + p * .25 + o, c - p * .6 + o * .6, c - p, c - p * .5 - o * .7, c + p * .3 - o));
			}
		}
	}

	sealed class Launcher : Window
	{
		readonly Updater up; readonly Scene scene = new Scene(); readonly System.Windows.Controls.Canvas page = new System.Windows.Controls.Canvas { Width = Scene.W, Height = Scene.H, Background = Brushes.Transparent }; readonly Press enter, retry, repair, folder; readonly string server; readonly bool play; readonly Stopwatch watch = Stopwatch.StartNew(); double last;
		volatile string head = "", more = "", tale = ""; double bar; volatile int state; bool closing; Thread worker; // state: 0 = at work, 1 = up to date, 2 = something is wrong, 3 = setting out
		public Launcher(Updater u, string server, bool play)
		{
			up = u; this.server = server; this.play = play; Title = "Last Tide"; WindowStyle = WindowStyle.None; ResizeMode = ResizeMode.CanMinimize; Background = Paint.Solid(Paint.Ink); WindowStartupLocation = WindowStartupLocation.CenterScreen; UseLayoutRounding = true; SizeToContent = SizeToContent.Manual;
			double big = Math.Max(.7, Math.Min(2.2, Math.Min(SystemParameters.WorkArea.Height / 1000, SystemParameters.WorkArea.Width / 1500))); Width = Scene.W * big; Height = Scene.H * big; page.LayoutTransform = new ScaleTransform(big, big); Content = page; RenderOptions.SetBitmapScalingMode(scene, BitmapScalingMode.HighQuality); TextOptions.SetTextFormattingMode(page, TextFormattingMode.Ideal);
			scene.Width = Scene.W; scene.Height = Scene.H; page.Children.Add(scene); enter = Add(new Press("Enter game", 1, 280, 84, 50, Enter), 784, 474); retry = Add(new Press("Try again", 2, 190, 46, 20, () => Work(false)), 829, 516); repair = Add(new Press("Repair", 0, 52, 26, 16, () => Work(true)), 644, 519); folder = Add(new Press("Open folder", 0, 84, 26, 16, Folder), 544, 519);
			Add(new Press("_", 3, 40, 32, 0, () => WindowState = WindowState.Minimized), Scene.W - 82, 2); Add(new Press("x", 3, 40, 32, 0, Close), Scene.W - 42, 2); Show(0);
			scene.MouseLeftButtonDown += (s, e) => { try { DragMove(); } catch (InvalidOperationException) { } }; KeyDown += (s, e) => { if (e.Key == Key.Escape) Close(); }; AutomationProperties.SetName(this, "Last Tide");
			up.Say = (a, b) => { head = a; more = b; }; up.Bar = k => Volatile.Write(ref bar, k);
			Loaded += (s, e) => { CompositionTarget.Rendering += (o, a) => Frame(); Work(false); new Thread(Listen) { IsBackground = true }.Start(); };
			Closing += (s, e) => { closing = true; up.Stop = true; }; // whatever was fetched so far stays, and the next start goes on from there
		}
		Press Add(Press p, double x, double y) { System.Windows.Controls.Canvas.SetLeft(p, x); System.Windows.Controls.Canvas.SetTop(p, y); page.Children.Add(p); return p; }
		void Show(int s) { state = s; Action<Press, bool> on = (p, b) => { p.Visibility = b ? Visibility.Visible : Visibility.Collapsed; p.K = 0; }; on(enter, s == 1); on(retry, s == 2); on(repair, s == 1); on(folder, s == 1); enter.Opacity = 0; if (s == 1) enter.Focus(); if (s == 2) retry.Focus(); if (s != 0) AutomationProperties.SetHelpText(this, head + ". " + more); }
		void Frame()
		{
			double now = watch.Elapsed.TotalSeconds; if (WindowState == WindowState.Minimized || now - last < (IsActive ? .008 : .05)) return; double dt = Math.Min(.1, now - last); last = now; Step(dt);
		}
		public void Step(double dt)
		{
			scene.Clock += dt; scene.Age += dt; double to = state == 1 || state == 3 ? 1 : Volatile.Read(ref bar); scene.Shown = to < scene.Shown - .25 && state == 0 ? to : scene.Shown + (to - scene.Shown) * Math.Min(1, dt * 7); scene.Head = head; scene.More = more; scene.Tale = tale; scene.Alarm = state == 2 ? 1 : 0; scene.Ready = state == 1 || state == 3 ? Math.Min(1, scene.Ready + dt * 2) : 0; if (state == 3) scene.Going = Math.Min(.55, scene.Going + dt * .8); else scene.Going = 0;
			var m = up.Newest; if (m != null && !string.IsNullOrEmpty(m.note)) { scene.NewsHead = "New in build " + m.build; scene.News = m.note; } enter.Opacity = Math.Min(1, enter.Opacity + (enter.IsVisible ? dt * 4 : 0)); foreach (UIElement e in page.Children) { var p = e as Press; if (p != null) p.Step(dt); } scene.InvalidateVisual();
		}
		void Work(bool deep)
		{
			if (worker != null && worker.IsAlive) return; Show(0); up.Stop = false; head = deep ? "Checking the game files" : "Checking for updates"; more = "";
			worker = new Thread(() =>
			{
				Exception bad = null; try { up.Run(deep); } catch (Exception e) { bad = e; }
				Dispatcher.BeginInvoke(new Action(() =>
				{
					if (closing || bad is OperationCanceledException) return; if (bad != null) { var o = bad as Oops; up.Log((o == null ? "FAILED: " + bad : "stopped: " + o.Message)); head = o != null ? o.Message : "Something went wrong"; more = o != null ? o.More : "Try again. If it keeps happening, get the zip from GitHub instead."; Volatile.Write(ref bar, 0); Show(2); return; }
					if (up.Replaced) { Close(); return; } more = ""; Show(1); if (play) Enter();
				}));
			}) { IsBackground = true }; worker.Start();
		}
		void Folder() { try { Process.Start("explorer.exe", "\"" + up.Game + "\""); } catch (Exception) { } }
		void Enter()
		{
			if (state != 1) return; Process p; try { p = up.Start(); } catch (Exception e) { var o = e as Oops; up.Log("starting: " + e.Message); head = o != null ? o.Message : "The game could not be started"; more = o != null ? o.More : "Windows would not open it. A virus scanner may be holding it back."; Show(2); return; }
			head = "Setting out"; more = ""; Show(3); var from = DateTime.UtcNow;
			new Thread(() =>
			{
				for (; ; )
				{
					Thread.Sleep(200); var been = (DateTime.UtcNow - from).TotalSeconds; bool open = false; try { foreach (var q in Process.GetProcessesByName("LastTide-Win64-Shipping")) { if (q.MainWindowHandle != IntPtr.Zero && q.MainWindowTitle.StartsWith("Last Tide")) open = true; q.Dispose(); } } catch (Exception) { }
					bool gone = false; try { gone = p.HasExited; } catch (Exception) { }
					if (open || (gone && been > 25) || been > 90) { Thread.Sleep(open ? 700 : 0); Dispatcher.BeginInvoke(new Action(Close)); return; }
					if (gone) { int code = 0; try { code = p.ExitCode; } catch (Exception) { } if (code == 0) { Dispatcher.BeginInvoke(new Action(Close)); return; } up.Log("the game ended at once: " + code); Dispatcher.BeginInvoke(new Action(() => { head = "The game closed again at once"; more = "Update your graphics driver and try again. If that does not help, press Repair next time."; Show(2); })); return; }
				}
			}) { IsBackground = true }.Start();
		}
		// The free game server sleeps when nobody plays. Asking after it here wakes it while the update runs.
		void Listen()
		{
			for (tale = "Waking the game server"; !closing; Thread.Sleep(20000))
				try { var r = (HttpWebRequest)WebRequest.Create(server + "/health"); r.UserAgent = "LastTide-Launcher"; r.Timeout = r.ReadWriteTimeout = 90000; using (var a = r.GetResponse()) using (var s = new StreamReader(a.GetResponseStream())) tale = "Server online, " + Convert.ToInt32(Disk.Json<Dictionary<string, object>>(s.ReadToEnd())["players"]) + " playing"; }
				catch (Exception) { tale = "Game server not answering"; }
		}
		// A picture of the window without opening it, to check how it looks.
		public void Picture(string file, int s, double k, string a, string b, string t, double big)
		{
			Volatile.Write(ref bar, k); head = a; more = b; tale = t; Show(s); page.LayoutTransform = Transform.Identity; page.Measure(new Size(Scene.W, Scene.H)); page.Arrange(new Rect(0, 0, Scene.W, Scene.H)); for (int i = 0; i < 90; i++) Step(.05); enter.Opacity = 1; if (s == 2) retry.K = 0; page.UpdateLayout();
			var r = new RenderTargetBitmap((int)(Scene.W * big), (int)(Scene.H * big), 96 * big, 96 * big, PixelFormats.Pbgra32); r.Render(page); var e = new PngBitmapEncoder(); e.Frames.Add(BitmapFrame.Create(r)); using (var f = File.Create(file)) e.Save(f);
		}
	}

	static class Start
	{
		[DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n);
		[STAThread]
		static int Main(string[] args)
		{
			Func<string, string> given = n => { var a = args.FirstOrDefault(q => q.StartsWith("--" + n + "=")); return a == null ? null : a.Substring(n.Length + 3); }; var self = Process.GetCurrentProcess().MainModule.FileName;
			var home = given("home") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs\\Last Tide"); Directory.CreateDirectory(home); var feed = given("feed"); Uri u; if (feed != null && !(Uri.TryCreate(feed, UriKind.Absolute, out u) && u.IsLoopback)) feed = null; // another feed is only for trying things out on this computer
			var log = Path.Combine(home, "Launcher.log"); try { if (File.Exists(log) && new FileInfo(log).Length > 200000) File.Delete(log); } catch (Exception) { }
			var up = new Updater { Home = home, Self = self, SelfArgs = args, Game = given("game") ?? Updater.Find(self, home), Log = s => { try { lock (args) File.AppendAllText(log, DateTime.UtcNow.ToString("yyyy-MM-dd HH:mm:ss ") + s + "\r\n"); } catch (Exception) { } } }; if (feed != null) up.Feed = feed;
			AppDomain.CurrentDomain.UnhandledException += (s, e) => up.Log("CRASHED: " + e.ExceptionObject); Updater.Sweep(self);
			if (args.Contains("--quiet")) { try { up.Run(args.Contains("--deep")); up.Log("quiet: " + (up.Replaced ? "replaced" : "build " + up.Installed())); return 0; } catch (Exception e) { up.Log("quiet: " + e.Message); return 1; } }
			bool mine; using (var one = new Mutex(true, "LastTideLauncher", out mine))
			{
				Paint.Fonts(home); var show = given("picture"); if (show != null) return Pictures(up, show);
				if (!mine) { foreach (var p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(self))) if (p.Id != Process.GetCurrentProcess().Id && p.MainWindowHandle != IntPtr.Zero) { ShowWindow(p.MainWindowHandle, 9); SetForegroundWindow(p.MainWindowHandle); } return 0; }
				var app = new Application(); app.DispatcherUnhandledException += (s, e) => { up.Log("FAILED: " + e.Exception); }; return app.Run(new Launcher(up, "https://last-tide.onrender.com", args.Contains("--play")));
			}
		}
		static int Pictures(Updater up, string to)
		{
			Directory.CreateDirectory(to); up.Newest = new Manifest { build = 2, note = "A launcher that keeps the game up to date.\nEnemy water opens around you and whoever you aim at, so you can see the fight.\nThe menu tells you when a newer build is out." };
			Action<string, int, double, string, string, string> one = (n, s, k, a, b, t) => new Launcher(up, "", false).Picture(Path.Combine(to, n + ".png"), s, k, a, b, t, 1);
			one("1 update", 0, .42, "Downloading the update", "38 of 91 MB  ·  24.6 MB a second", "Waking the game server"); one("2 ready", 1, 1, "Up to date, build 2", "", "Server online, 3 playing"); one("3 wrong", 2, 0, "Could not check for updates", "The game only starts on the latest build. Check your internet connection and try again.", "Game server not answering"); one("4 setting out", 3, 1, "Setting out", "", "Server online, 3 playing"); return 0;
		}
	}
}
