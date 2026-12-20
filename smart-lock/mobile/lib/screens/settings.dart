import 'package:flutter/material.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';
import 'change_pin.dart';
class SettingsScreen extends StatelessWidget{
 final AppState app;
 const SettingsScreen({super.key,required this.app});
 @override Widget build(BuildContext context)=>page([
   connectionBanner(app),gap(),title('Cài đặt'),gap(),
   panel(Row(children:[const CircleAvatar(radius:26,backgroundColor:Color(0xffDBEAFE),child:Icon(Icons.person_outline,color:primary)),
     const SizedBox(width:12),Expanded(child:stack([Text(app.username,style:const TextStyle(fontSize:17,fontWeight:FontWeight.w700)),sub(app.role)]))])),
   gap(),panel(stack([
     ListTile(contentPadding:EdgeInsets.zero,leading:const Icon(Icons.dns_outlined,color:primary),title:const Text('Máy chủ'),subtitle:Text('${app.server}\nĐăng xuất để đổi địa chỉ.')),
     const Divider(),ListTile(contentPadding:EdgeInsets.zero,leading:const Icon(Icons.password_rounded,color:primary),title:const Text('Đổi mã PIN'),trailing:const Icon(Icons.chevron_right),enabled:app.pinAllowed,
       onTap:app.pinAllowed?()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>ChangePinScreen(app:app))):null),
     const Divider(),const ListTile(contentPadding:EdgeInsets.zero,leading:Icon(Icons.info_outline,color:muted),title:Text('Phiên bản'),subtitle:Text('1.1 • API v1')),
   ])),gap(),if(app.busy)const LinearProgressIndicator(),
   OutlinedButton.icon(onPressed:app.busy?null:app.logout,icon:const Icon(Icons.logout,color:danger),label:const Text('Đăng xuất',style:TextStyle(color:danger))),
 ]);
}
