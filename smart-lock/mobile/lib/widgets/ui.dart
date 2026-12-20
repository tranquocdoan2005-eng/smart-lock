import 'package:flutter/material.dart';
import '../models/app_state.dart';

const primary = Color(0xff2563EB);
const ink = Color(0xff0F172A);
const muted = Color(0xff64748B);
const bg = Color(0xffF4F7FB);
const borderColor = Color(0xffE2E8F0);
const success = Color(0xff16A34A);
const danger = Color(0xffDC2626);
const warning = Color(0xffD97706);

ThemeData lockTheme() => ThemeData(
  useMaterial3: true,
  colorScheme: ColorScheme.fromSeed(seedColor: primary, primary: primary, surface: Colors.white),
  scaffoldBackgroundColor: bg,
  fontFamily: null,
  appBarTheme: const AppBarTheme(backgroundColor: bg, foregroundColor: ink, elevation: 0),
  inputDecorationTheme: InputDecorationTheme(
    filled: true, fillColor: bg,
    border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: borderColor)),
    enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: borderColor)),
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
  ),
  filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(
    minimumSize: const Size(0, 48), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)))),
  outlinedButtonTheme: OutlinedButtonThemeData(style: OutlinedButton.styleFrom(
    minimumSize: const Size(0, 48), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)), side: const BorderSide(color: borderColor))),
  navigationBarTheme: const NavigationBarThemeData(backgroundColor: Colors.white, indicatorColor: Color(0xffDBEAFE)),
);

Widget gap([double height = 16]) => SizedBox(height: height);
Widget title(String text) => Text(text, style: const TextStyle(color: ink, fontSize: 24, fontWeight: FontWeight.w800));
Widget sub(String text) => Text(text, style: const TextStyle(color: muted, fontSize: 13));
Widget stack(List<Widget> children) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children);
Widget panel(Widget child, {EdgeInsets padding = const EdgeInsets.all(16)}) => Container(
  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12),
    border: Border.all(color: borderColor), boxShadow: const [BoxShadow(color: Color(0x080F172A), blurRadius: 14, offset: Offset(0,4))]),
  child: Material(type: MaterialType.transparency, borderRadius: BorderRadius.circular(12), child: Padding(padding:padding,child:child)),
);
Widget page(List<Widget> children) => SafeArea(child: Center(child: ConstrainedBox(
  constraints: const BoxConstraints(maxWidth: 480),
  child: ListView(padding: const EdgeInsets.fromLTRB(20,16,20,24), children: children),
)));
Widget connectionBanner(AppState app) {
  final d=app.device;
  final mock=d?.mode=='mock';
  final online=app.backendOnline&&d?.connection=='online'&&!(d?.stale??true);
  final label = !app.backendOnline?'Chưa kết nối Backend':d==null?'Đang tải trạng thái':d.connection=='offline'?'Arduino mất kết nối':d.stale?'Dữ liệu cũ':online?'Đã kết nối thiết bị':'Chưa rõ trạng thái';
  return Container(padding:const EdgeInsets.all(12),
    decoration:BoxDecoration(color:online&&!mock?const Color(0xffDCFCE7):const Color(0xffFFF7ED),borderRadius:BorderRadius.circular(12)),
    child:Row(children:[Icon(online?Icons.cloud_done_outlined:Icons.cloud_off_outlined,color:online&&!mock?success:warning,size:20),
      const SizedBox(width:8),Expanded(child:Text('${mock?'DỮ LIỆU GIẢ LẬP • ':d?.mode=='hardware'?'THIẾT BỊ THẬT • ':''}$label',style:const TextStyle(fontSize:12,fontWeight:FontWeight.w600,color:ink)))]));
}
Widget brand({bool large = false}) => Row(mainAxisAlignment: large ? MainAxisAlignment.center : MainAxisAlignment.start, children: [
  Container(width: large ? 58 : 40, height: large ? 58 : 40, decoration: BoxDecoration(color: primary, borderRadius: BorderRadius.circular(12)),
    child: Icon(Icons.shield_rounded, color: Colors.white, size: large ? 34 : 24)),
  const SizedBox(width: 12),
  Text('SmartLock', style: TextStyle(fontSize: large ? 30 : 23, fontWeight: FontWeight.w800, color: ink)),
]);
String formatTime(DateTime? t) {
  if (t == null) return 'Chưa cập nhật';
  final local = t.toUtc().add(const Duration(hours: 7));
  String two(int x) => x.toString().padLeft(2,'0');
  return '${two(local.hour)}:${two(local.minute)}:${two(local.second)} • ${two(local.day)}/${two(local.month)}/${local.year}';
}
Widget eventTile(LockEvent e) => ListTile(
  contentPadding: EdgeInsets.zero,
  leading: CircleAvatar(backgroundColor: e.failed ? const Color(0xffFEE2E2) : e.succeeded ? const Color(0xffDCFCE7) : bg,
    child: Icon(e.failed ? Icons.error_outline : e.succeeded ? Icons.check_rounded : Icons.info_outline, color: e.failed ? danger : e.succeeded ? success : muted)),
  title: Text(e.label, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
  subtitle: Text('${formatTime(e.time)}\n${e.source}', style: const TextStyle(fontSize: 11, color: muted)),
);
