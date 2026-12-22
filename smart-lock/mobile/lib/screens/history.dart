import 'package:flutter/material.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';
class HistoryScreen extends StatefulWidget {
  final AppState app;
  const HistoryScreen({super.key,required this.app});
  @override State<HistoryScreen> createState()=>_HistoryScreenState();
}
class _HistoryScreenState extends State<HistoryScreen>{
  int filter=0;
  @override Widget build(BuildContext context){
    final app=widget.app;
    final items=app.events.where((e)=>filter==0||(filter==1?e.succeeded:e.failed)).toList();
    return page([connectionBanner(app),gap(),
      Row(children:[Expanded(child:title('Lịch sử')),IconButton(tooltip:'Làm mới lịch sử',onPressed:app.loadingEvents?null:()=>app.loadEvents(reset:true),icon:const Icon(Icons.refresh))]),
      sub('Nhật ký từ Backend • Giờ Việt Nam (UTC+7)'),gap(),
      Row(children:[
        Expanded(child:panel(stack([sub('Thành công (đã tải)'),gap(4),Text('${app.events.where((e)=>e.succeeded).length}',style:const TextStyle(fontSize:28,color:success,fontWeight:FontWeight.w800))]))),
        const SizedBox(width:12),Expanded(child:panel(stack([sub('Thất bại (đã tải)'),gap(4),Text('${app.events.where((e)=>e.failed).length}',style:const TextStyle(fontSize:28,color:danger,fontWeight:FontWeight.w800))]))),
      ]),gap(),Wrap(spacing:8,children:[for(var i=0;i<3;i++)ChoiceChip(label:Text(['Tất cả','Thành công','Thất bại'][i]),selected:filter==i,onSelected:(_)=>setState(()=>filter=i))]),
      gap(12),if(app.loadingEvents)const LinearProgressIndicator(),if(app.eventsError.isNotEmpty)...[Text(app.eventsError,style:const TextStyle(color:danger)),gap(8)],
      panel(items.isEmpty?const Padding(padding:EdgeInsets.symmetric(vertical:24),child:Center(child:Text('Chưa có hoạt động phù hợp',style:TextStyle(color:muted)))):stack([for(var i=0;i<items.length;i++)...[if(i>0)const Divider(height:1),eventTile(items[i])]])),
      if(app.nextCursor!=null)...[gap(12),OutlinedButton(onPressed:app.loadingEvents?null:()=>app.loadEvents(),child:const Text('Tải thêm'))],
    ]);
  }
}
