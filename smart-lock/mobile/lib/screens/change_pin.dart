import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';
class ChangePinScreen extends StatefulWidget{
 final AppState app;
 const ChangePinScreen({super.key,required this.app});
 @override State<ChangePinScreen> createState()=>_ChangePinScreenState();
}
class _ChangePinScreenState extends State<ChangePinScreen>{
 final old=TextEditingController(),next=TextEditingController(),confirm=TextEditingController();
 bool submitting=false;String error='';
 @override void initState(){super.initState();widget.app.addListener(onState);}
 void onState(){
   if(!mounted)return;
   if(!widget.app.loggedIn){WidgetsBinding.instance.addPostFrameCallback((_){if(mounted&&ModalRoute.of(context)?.isCurrent==true)Navigator.pop(context);});}
   else setState((){});
 }
 @override void dispose(){widget.app.removeListener(onState);old.dispose();next.dispose();confirm.dispose();super.dispose();}
 Widget field(TextEditingController c,String label)=>TextField(controller:c,enabled:!submitting&&widget.app.pinAllowed,obscureText:true,autocorrect:false,enableSuggestions:false,keyboardType:TextInputType.number,inputFormatters:[FilteringTextInputFormatter.digitsOnly,LengthLimitingTextInputFormatter(8)],decoration:InputDecoration(labelText:label,prefixIcon:const Icon(Icons.lock_outline)));
 Future<void> save()async{
   if(!widget.app.pinAllowed||submitting)return;
   if(!widget.app.validPin(old.text)||!widget.app.validPin(next.text)||next.text!=confirm.text){setState(()=>error='PIN phải gồm 4–8 số; hai PIN mới phải khớp.');return;}
   final a=old.text,b=next.text;old.clear();next.clear();confirm.clear();
   setState((){error='';submitting=true;});final ok=await widget.app.changePin(a,b);
   if(!mounted)return;
   setState(()=>submitting=false);
   if(ok&&widget.app.loggedIn&&ModalRoute.of(context)?.isCurrent==true)Navigator.pop(context,true);
 }
 @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Đổi mã PIN')),body:page([
   connectionBanner(widget.app),gap(),title('Đổi mã PIN'),sub('4–8 chữ số. PIN được thiết bị kiểm tra.'),gap(),
   panel(stack([field(old,'PIN hiện tại'),gap(12),field(next,'PIN mới'),gap(12),field(confirm,'Xác nhận PIN mới'),gap(),
     FilledButton(onPressed:submitting||!widget.app.pinAllowed?null:save,child:const Text('Lưu mã PIN')),
     if(submitting)...[gap(8),const LinearProgressIndicator()],
     if(error.isNotEmpty||widget.app.commandMessage.isNotEmpty)...[gap(8),Text(error.isNotEmpty?error:widget.app.commandMessage,style:TextStyle(color:error.isNotEmpty||widget.app.commandError?danger:muted))],
   ])),
 ]));
}
