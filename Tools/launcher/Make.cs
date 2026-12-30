// The other end of the launcher: compares two builds and writes only what changed.
//   Make.exe patch OLD_FOLDER NEW_FOLDER FROM TO OUT.ltp         writes the patch, puts it on a copy of nothing but the old files, and checks that the new build comes out
//   Make.exe files FOLDER OUT.json                               lists a build's files with their sums, for the manifest
//   Make.exe sum FILE...                                         size and sum of each file
//   Make.exe back PICTURE.png FROM TO OUT.jpg                    the launcher's backdrop, from a picture of the shore. Only the columns FROM to TO are free of menus; the rest is filled in from their edges
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;

namespace LastTide
{
	public static class Differ
	{
		struct Step { public int Kind; public long At, N, New; }

		// Finds stretches of the new file in the old one. A stretch may have small differences in it: in a program most addresses shift a little while everything around them stays.
		public static unsafe void Write(byte[] a, byte[] b, Stream steps, Stream plus, Stream fresh)
		{
			var list = new List<Step>(); int gap = a.Length > 300000000 ? 8 : 4, bits = 20; while ((1L << bits) < a.Length / gap && bits < 27) bits++;
			var seen = new int[1 << bits]; int shift = 64 - bits; const ulong M1 = 0x9E3779B97F4A7C15UL, M2 = 0xC2B2AE3D27D4EB4FUL;
			fixed (byte* A = a, B = b)
			{
				for (int i = 0; i + 16 <= a.Length; i += gap) { ulong h = (*(ulong*)(A + i) * M1 ^ *(ulong*)(A + i + 8)) * M2; seen[h >> shift] = i + 1; }
				int done = 0, s = 0, lean = 0; bool led = false; // done: written so far. lean: where the last stretch lay, tried first
				while (s + 16 <= b.Length)
				{
					int at = -1; ulong x = *(ulong*)(B + s), y = *(ulong*)(B + s + 8);
					if (led) { long c = (long)s + lean; if (c >= 0 && c + 16 <= a.Length && *(ulong*)(A + c) == x && *(ulong*)(A + c + 8) == y) at = (int)c; }
					if (at < 0) { int c = seen[((x * M1 ^ y) * M2) >> shift] - 1; if (c >= 0 && *(ulong*)(A + c) == x && *(ulong*)(A + c + 8) == y) at = c; }
					if (at < 0) { s++; continue; }
					// How far on it still is mostly the same: a byte that fits counts one, one that does not costs one.
					int n = 16, best = 16, score = 16, top = 16; while (s + n < b.Length && at + n < a.Length)
					{
						if (s + n + 8 <= b.Length && at + n + 8 <= a.Length && *(ulong*)(B + s + n) == *(ulong*)(A + at + n)) { n += 8; score += 8; if (score > top) { top = score; best = n; } continue; }
						if (B[s + n] == A[at + n]) { score++; n++; if (score > top) { top = score; best = n; } } else { score -= 1; n++; if (score < top - 48) break; }
					}
					int back = 0; score = 0; top = 0; for (int k = 1; s - k >= done && at - k >= 0; k++) { if (B[s - k] == A[at - k]) { if (++score > top) { top = score; back = k; } } else if (--score < top - 24) break; }
					if (best + back < 40) { s++; continue; } // too short to be worth a step
					int from = s - back; if (from > done) list.Add(new Step { Kind = 2, N = from - done, New = done });
					// Long runs that are exactly the same are only named. The rest is stored as differences.
					int p = from, end = s + best, off = at - s, run = from;
					while (p < end)
					{
						int q = p; while (q + 8 <= end && *(ulong*)(B + q) == *(ulong*)(A + q + off)) q += 8; while (q < end && B[q] == A[q + off]) q++;
						if (q - p >= 512) { if (p > run) list.Add(new Step { Kind = 1, At = run + off, N = p - run, New = run }); list.Add(new Step { Kind = 0, At = p + off, N = q - p, New = p }); run = q; }
						p = q; while (p < end && B[p] != A[p + off]) p++;
					}
					if (end > run) list.Add(new Step { Kind = 1, At = run + off, N = end - run, New = run });
					done = s = end; lean = off; led = true;
				}
				if (done < b.Length) list.Add(new Step { Kind = 2, N = b.Length - done, New = done });
				var t = new byte[1 << 18]; var w = new BinaryWriter(steps);
				foreach (var q in list)
				{
					w.Write((byte)q.Kind); if (q.Kind < 2) w.Write(q.At); w.Write(q.N); if (q.Kind == 2) { fresh.Write(b, (int)q.New, (int)q.N); continue; } if (q.Kind == 0) continue;
					for (long i = 0; i < q.N;) { int n = (int)Math.Min(t.Length, q.N - i); for (int k = 0; k < n; k++) t[k] = (byte)(B[q.New + i + k] - A[q.At + i + k]); plus.Write(t, 0, n); i += n; }
				}
				w.Write((byte)255); w.Flush();
			}
		}
	}

	public static class Maker
	{
		public static List<FileNote> List(string dir)
		{
			var root = Path.GetFullPath(dir).TrimEnd('\\') + "\\"; if (!Directory.Exists(root)) throw new Exception("no such folder: " + dir);
			return Directory.GetFiles(root, "*", SearchOption.AllDirectories).Select(f => f.Substring(root.Length)).Where(r => r != "build.json" && !r.StartsWith(".update\\") && !r.StartsWith("LastTide\\Saved\\"))
				.OrderBy(r => r, StringComparer.Ordinal).AsParallel().AsOrdered().WithDegreeOfParallelism(4).Select(r => new FileNote { path = r.Replace('\\', '/'), size = new FileInfo(root + r).Length, sha256 = Disk.Hash(root + r) }).ToList();
		}
		public static Plan Patch(string old, string neu, int from, int to, string file, Action<string> say)
		{
			var a = List(old).ToDictionary(f => f.path, StringComparer.OrdinalIgnoreCase); var b = List(neu); var plan = new Plan { from = from, to = to }; if (File.Exists(file)) File.Delete(file);
			using (var z = ZipFile.Open(file, ZipArchiveMode.Create))
			{
				foreach (var f in b)
				{
					FileNote o; bool had = a.TryGetValue(f.path, out o); a.Remove(f.path); if (had && o.sha256 == f.sha256) continue;
					var c = new Change { path = f.path, size = f.size, sha256 = f.sha256, n = plan.files.Count, how = had && f.size > 65536 && o.size > 65536 ? "diff" : "new" }; plan.files.Add(c); var data = File.ReadAllBytes(Path.Combine(neu, f.path));
					if (c.how == "new") using (var s = z.CreateEntry(c.n + ".new", CompressionLevel.Optimal).Open()) s.Write(data, 0, data.Length);
					else
					{
						var steps = new MemoryStream(); var plus = new MemoryStream(); var fresh = new MemoryStream(); Differ.Write(File.ReadAllBytes(Path.Combine(old, o.path)), data, steps, plus, fresh);
						foreach (var q in new[] { new { n = "steps", s = steps }, new { n = "plus", s = plus }, new { n = "fresh", s = fresh } }) using (var s = z.CreateEntry(c.n + "." + q.n, CompressionLevel.Optimal).Open()) { q.s.Position = 0; q.s.CopyTo(s); }
						say(string.Format("{0}: {1:0.0} MB, of which {2:0.0} MB new and {3:0.0} MB slightly changed", f.path, f.size / 1e6, fresh.Length / 1e6, plus.Length / 1e6));
					}
				}
				foreach (var g in a.Values) plan.files.Add(new Change { path = g.path, how = "gone", n = plan.files.Count });
				using (var w = new StreamWriter(z.CreateEntry("patch.json").Open())) w.Write(Disk.Json(plan));
			}
			// Trust nothing: make each changed file again from the old one, the way the launcher will.
			using (var z = ZipFile.OpenRead(file)) foreach (var c in plan.files.Where(q => q.how == "diff"))
				{
					var t = file + ".check"; using (var s = z.GetEntry(c.n + ".steps").Open()) using (var p = z.GetEntry(c.n + ".plus").Open()) using (var n = z.GetEntry(c.n + ".fresh").Open()) using (var o = File.Create(t)) Diff.Apply(Path.Combine(old, c.path), s, p, n, o);
					var sum = Disk.Hash(t); File.Delete(t); if (sum != c.sha256) throw new Exception("the patch does not give back " + c.path);
				}
			return plan;
		}
#if MAKE
		[STAThread]
		public static int Main(string[] a)
		{
			try
			{
				var t = System.Diagnostics.Stopwatch.StartNew();
				if (a.Length == 6 && a[0] == "patch")
				{
					var p = Patch(a[1], a[2], int.Parse(a[3]), int.Parse(a[4]), a[5], Console.WriteLine);
					Console.WriteLine("{0} changed, {1} new, {2} gone. {3} is {4:0.0} MB, {5}. {6:0} s", p.files.Count(f => f.how == "diff"), p.files.Count(f => f.how == "new"), p.files.Count(f => f.how == "gone"), a[5], new FileInfo(a[5]).Length / 1e6, Disk.Hash(a[5]), t.Elapsed.TotalSeconds); return 0;
				}
				if (a.Length == 3 && a[0] == "files") { var l = List(a[1]); File.WriteAllText(a[2], Disk.Json(l)); Console.WriteLine("{0} files, {1:0} MB", l.Count, l.Sum(f => f.size) / 1e6); return 0; }
				if (a.Length > 1 && a[0] == "sum") { foreach (var f in a.Skip(1)) Console.WriteLine("{0} {1} {2}", new FileInfo(f).Length, Disk.Hash(f), f); return 0; }
				if (a.Length == 5 && a[0] == "back")
				{
					var p = new System.Windows.Media.Imaging.PngBitmapDecoder(new Uri(Path.GetFullPath(a[1])), System.Windows.Media.Imaging.BitmapCreateOptions.IgnoreColorProfile, System.Windows.Media.Imaging.BitmapCacheOption.OnLoad).Frames[0]; int w = p.PixelWidth, h = p.PixelHeight, x0 = int.Parse(a[2]), x1 = Math.Min(w, int.Parse(a[3])); var v = new System.Windows.Media.DrawingVisual();
					Func<int, int, System.Windows.Media.ImageSource> cut = (x, n) => new System.Windows.Media.Imaging.CroppedBitmap(p, new System.Windows.Int32Rect(x, 0, n, h));
					using (var d = v.RenderOpen()) { if (x0 > 0) d.DrawImage(cut(x0, 3), new System.Windows.Rect(0, 0, x0 + 1, h)); if (x1 < w) d.DrawImage(cut(x1 - 3, 3), new System.Windows.Rect(x1 - 1, 0, w - x1 + 1, h)); d.DrawImage(cut(x0, x1 - x0), new System.Windows.Rect(x0, 0, x1 - x0, h)); }
					var t2 = new System.Windows.Media.Imaging.RenderTargetBitmap(w, h, 96, 96, System.Windows.Media.PixelFormats.Pbgra32); t2.Render(v); var e = new System.Windows.Media.Imaging.JpegBitmapEncoder { QualityLevel = 88 }; e.Frames.Add(System.Windows.Media.Imaging.BitmapFrame.Create(t2)); using (var o = File.Create(a[4])) e.Save(o); Console.WriteLine("{0} x {1}, {2:0} KB", w, h, new FileInfo(a[4]).Length / 1e3); return 0;
				}
				Console.WriteLine("see the top of Make.cs"); return 2;
			}
			catch (Exception e) { Console.WriteLine("FAILED: " + e); return 1; }
		}
#endif
	}
}
