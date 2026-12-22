import 'package:flutter/material.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';

class ControlScreen extends StatefulWidget {
  final AppState app;
  const ControlScreen({super.key, required this.app});
  @override
  State<ControlScreen> createState() => _ControlScreenState();
}
class _ControlScreenState extends State<ControlScreen> {
  String pin = '';
  AppState get app => widget.app;
  DeviceStatus? get d => app.device;
  bool get unlocked => d?.bolt=='unlocked';
  bool get known => app.backendOnline&&d!=null&&d!.connection=='online'&&!d!.stale;
  void key(String k) {
    setState(() {
      if (k=='clear') { pin=''; }
      else if (k=='back') { if(pin.isNotEmpty) pin=pin.substring(0,pin.length-1); }
      else if(pin.length<8) { pin+=k; }
    });
  }
  Future<void> unlock() async {
    final entered=pin;setState(()=>pin='');await app.unlock(entered);
  }
  @override void didUpdateWidget(covariant ControlScreen oldWidget){
    super.didUpdateWidget(oldWidget);if(!app.pinAllowed)pin='';
  }
  Widget status() => Container(
    padding:const EdgeInsets.all(20),
    decoration:BoxDecoration(borderRadius:BorderRadius.circular(12),
      gradient: const LinearGradient(begin:Alignment.topLeft,end:Alignment.bottomRight,colors:[ink,Color(0xff1D4ED8)])),
    child:stack([
      Row(children:[const Icon(Icons.sensors,color:Colors.white70,size:18),const SizedBox(width:8),Text(d?.deviceId??'—',style:const TextStyle(color:Colors.white70,fontWeight:FontWeight.w600)),const Spacer(),Text(d?.mode=='mock'?'Giả lập':d?.mode=='hardware'?'Thật':'Chưa rõ',style:const TextStyle(color:Colors.white70))]),
      gap(18),
      Center(child:AnimatedContainer(duration:const Duration(milliseconds:200),width:84,height:84,
        decoration:BoxDecoration(shape:BoxShape.circle,color:known&&unlocked?const Color(0xff16834B):const Color(0xff365EAC),border:Border.all(color:Colors.white30,width:2)),
        child:Icon(!known||d?.bolt=='unknown'?Icons.help_outline:unlocked?Icons.lock_open_rounded:Icons.lock_rounded,color:Colors.white,size:42))),
      gap(12),
      Text(!known||d?.bolt=='unknown'?'Chưa xác nhận':unlocked?'Đã ra lệnh mở':'Đã ra lệnh khóa',textAlign:TextAlign.center,style:const TextStyle(color:Colors.white,fontWeight:FontWeight.w800,fontSize:23)),
      const Text('Trạng thái lệnh chốt',textAlign:TextAlign.center,style:TextStyle(color:Colors.white70,fontSize:12)),
      gap(), const Divider(color:Colors.white24),
      Row(children:[const Icon(Icons.door_front_door_outlined,color:Colors.white70),const SizedBox(width:8),const Text('Cánh cửa',style:TextStyle(color:Colors.white70)),const Spacer(),Text(!known?'Chưa rõ':d?.door=='closed'?'Đóng':d?.door=='open'?'Mở':'Chưa rõ',style:const TextStyle(color:Colors.white,fontWeight:FontWeight.w600))]),
    ]),
  );
  Widget keypad() => panel(stack([
    const Text('Nhập mã PIN',textAlign:TextAlign.center,style:TextStyle(color:ink,fontWeight:FontWeight.w700,fontSize:18)),
    gap(4),const Text('4–8 chữ số',textAlign:TextAlign.center,style:TextStyle(color:muted,fontSize:12)),
    gap(12),Row(mainAxisAlignment:MainAxisAlignment.center,children:List.generate(8,(i)=>Container(
      width:11,height:11,margin:const EdgeInsets.symmetric(horizontal:5),
      decoration:BoxDecoration(shape:BoxShape.circle,color:i<pin.length?primary:borderColor)))),
    gap(16),
    for(final row in [['1','2','3'],['4','5','6'],['7','8','9'],['clear','0','back']]) ...[
      Row(children:[for(var i=0;i<row.length;i++) ...[
        if(i>0) const SizedBox(width:8),
        Expanded(child:SizedBox(height:50,child:Material(color:bg,borderRadius:BorderRadius.circular(12),child:InkWell(
          borderRadius:BorderRadius.circular(12), onTap:!app.pinAllowed?null:()=>key(row[i]),
          child:Center(child:row[i]=='back'?const Icon(Icons.backspace_outlined,color:ink):Text(row[i]=='clear'?'Xóa hết':row[i],style:TextStyle(color:ink,fontSize:row[i]=='clear'?13:23,fontWeight:FontWeight.w600))),
        )))),
      ]]),gap(8),
    ],
    if((d?.remaining??0)>0) ...[Text('Khóa tạm thời • Còn ${d?.remaining??0} giây',textAlign:TextAlign.center,style:const TextStyle(color:warning,fontWeight:FontWeight.w600)),gap(8)],
    FilledButton.icon(onPressed:pin.length>=4&&app.pinAllowed?unlock:null,icon:const Icon(Icons.lock_open),label:const Text('Mở khóa')),
    gap(8),OutlinedButton.icon(onPressed:app.lockAllowed?(){setState(()=>pin='');app.lock();}:null,icon:const Icon(Icons.lock_outline),label:const Text('Khóa cửa')),
    if(app.busy) ...[gap(8),const LinearProgressIndicator()],
    if(app.commandMessage.isNotEmpty) ...[gap(12),Text(app.commandMessage,textAlign:TextAlign.center,style:TextStyle(color:app.commandError?danger:app.busy?muted:success,fontWeight:FontWeight.w600))],
    if(app.pendingId!=null&&!app.busy) OutlinedButton(onPressed:app.checkPending,child:const Text('Tra cứu lại kết quả lệnh')),
  ]));
  @override
  Widget build(BuildContext context)=>page([
    connectionBanner(app),gap(),title('Điều khiển'),sub('${app.username} • ${app.role}'),gap(),
    if(app.statusError.isNotEmpty)...[Text(app.statusError,style:const TextStyle(color:danger)),gap(8)],
    status(),gap(),keypad(),gap(),
    panel(stack([
      const Text('Cảnh báo hiện tại',style:TextStyle(fontWeight:FontWeight.w700,color:ink)),gap(8),
      Text(!known?'Chưa có dữ liệu hiện tại':d?.alarm=='door_open_too_long'?'Cửa mở quá lâu':d?.alarm=='door_open_while_locked'?'Cửa mở khi đã ra lệnh khóa':d?.alarm=='none'?'Không có cảnh báo':'Cảnh báo chưa xác định'),
      gap(8),sub('Số lần nhập sai: ${known?d?.failedAttempts:'—'}'),
      sub('Khoảng cách ngoài: ${known?d?.outside??'—':'—'} cm • trong: ${known?d?.inside??'—':'—'} cm'),
    ])),gap(),
    const Text('Lịch sử gần nhất',style:TextStyle(fontWeight:FontWeight.w700,fontSize:18,color:ink)),gap(8),
    panel(app.events.isEmpty?sub('Chưa có hoạt động'):stack([for(final e in app.events.take(3)) eventTile(e)])),
    gap(12),sub('Cập nhật: ${formatTime(d?.updatedAt)} (UTC+7)${known?'':' • Dữ liệu cũ hoặc chưa rõ'}'),
  ]);
}
