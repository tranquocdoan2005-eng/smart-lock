import 'package:flutter/material.dart';
import 'models/app_state.dart';
import 'screens/login.dart';
import 'screens/control.dart';
import 'screens/history.dart';
import 'screens/settings.dart';
import 'widgets/ui.dart';
void main() => runApp(const SmartLockApp());
class SmartLockApp extends StatefulWidget {
  const SmartLockApp({super.key});
  @override State<SmartLockApp> createState()=>_SmartLockAppState();
}
class _SmartLockAppState extends State<SmartLockApp> with WidgetsBindingObserver {
  final app=AppState();
  @override void initState(){super.initState();WidgetsBinding.instance.addObserver(this);app.init();}
  @override void didChangeAppLifecycleState(AppLifecycleState state){app.setActive(state==AppLifecycleState.resumed);}
  @override void dispose(){WidgetsBinding.instance.removeObserver(this);app.dispose();super.dispose();}
  @override Widget build(BuildContext context)=>MaterialApp(title:'SmartLock',debugShowCheckedModeBanner:false,theme:lockTheme(),
    home:AnimatedBuilder(animation:app,builder:(_,__)=>!app.ready?const Scaffold(body:Center(child:CircularProgressIndicator())):
      app.loggedIn?HomeScreen(app:app):LoginScreen(app:app)));
}
class HomeScreen extends StatefulWidget {
  final AppState app;
  const HomeScreen({super.key,required this.app});
  @override State<HomeScreen> createState()=>_HomeScreenState();
}
class _HomeScreenState extends State<HomeScreen>{
  int tab=0;
  @override Widget build(BuildContext context)=>Scaffold(
    appBar:AppBar(title:brand(),actions:[IconButton(tooltip:'Cập nhật trạng thái',onPressed:()=>widget.app.refresh(),icon:const Icon(Icons.refresh))]),
    body:switch(tab){0=>ControlScreen(app:widget.app),1=>HistoryScreen(app:widget.app),_=>SettingsScreen(app:widget.app)},
    bottomNavigationBar:NavigationBar(selectedIndex:tab,onDestinationSelected:(i){setState(()=>tab=i);if(i==1)widget.app.loadEvents(reset:true);},destinations:const[
      NavigationDestination(icon:Icon(Icons.shield_outlined),selectedIcon:Icon(Icons.shield),label:'Điều khiển'),
      NavigationDestination(icon:Icon(Icons.history),label:'Lịch sử'),
      NavigationDestination(icon:Icon(Icons.settings_outlined),label:'Cài đặt'),
    ]));
}
