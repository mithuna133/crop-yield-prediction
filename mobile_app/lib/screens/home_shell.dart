import 'package:flutter/material.dart';

import '../utils/constants.dart';
import 'dashboard_screen.dart';
import 'history_screen.dart';
import 'predict_screen.dart';
import 'profile_screen.dart';

class HomeShell extends StatefulWidget {
  final int initialIndex;

  const HomeShell({super.key, this.initialIndex = 0});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  late int _currentIndex;
  int _refreshTick = 0;

  @override
  void initState() {
    super.initState();
    _currentIndex = widget.initialIndex;
  }

  void _switchTab(int index) {
    setState(() {
      _currentIndex = index;
    });
  }

  void _triggerRefresh() {
    setState(() {
      _refreshTick++;
    });
  }

  @override
  Widget build(BuildContext context) {
    final screens = [
      DashboardScreen(
        refreshTick: _refreshTick,
        onStartPrediction: () => _switchTab(1),
        onViewHistory: () => _switchTab(2),
      ),
      PredictScreen(
        onPredictionSaved: _triggerRefresh,
        onNavigateToHistory: () => _switchTab(2),
      ),
      HistoryScreen(
        refreshTick: _refreshTick,
        onStartPrediction: () => _switchTab(1),
      ),
      ProfileScreen(refreshTick: _refreshTick),
    ];

    return Scaffold(
      body: IndexedStack(
        index: _currentIndex,
        children: screens,
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentIndex,
        backgroundColor: Colors.white,
        indicatorColor: AppTheme.lightMint,
        onDestinationSelected: _switchTab,
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home_rounded, color: AppTheme.primaryGreen),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.analytics_outlined),
            selectedIcon:
                Icon(Icons.analytics_rounded, color: AppTheme.primaryGreen),
            label: 'Predict',
          ),
          NavigationDestination(
            icon: Icon(Icons.history_outlined),
            selectedIcon:
                Icon(Icons.history_rounded, color: AppTheme.primaryGreen),
            label: 'History',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon:
                Icon(Icons.person_rounded, color: AppTheme.primaryGreen),
            label: 'Profile',
          ),
        ],
      ),
    );
  }
}
