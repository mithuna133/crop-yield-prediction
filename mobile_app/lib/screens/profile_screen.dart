import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../utils/constants.dart';
import '../widgets/server_settings_dialog.dart';
import 'login_screen.dart';

class ProfileScreen extends StatefulWidget {
  final int refreshTick;

  const ProfileScreen({super.key, required this.refreshTick});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  int _predictionCount = 0;

  @override
  void initState() {
    super.initState();
    _loadStats();
  }

  @override
  void didUpdateWidget(covariant ProfileScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.refreshTick != widget.refreshTick) {
      _loadStats();
    }
  }

  Future<void> _loadStats() async {
    try {
      final list = await ApiService.instance.fetchHistory();
      if (!mounted) return;
      setState(() => _predictionCount = list.length);
    } catch (_) {
      // Non-blocking stats load
    }
  }

  Future<void> _logout() async {
    await ApiService.instance.clearSession();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final user = ApiService.instance.currentUser;

    return Scaffold(
      appBar: AppBar(title: const Text('Farmer Profile')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Row(
                children: [
                  CircleAvatar(
                    radius: 30,
                    backgroundColor: AppTheme.lightMint,
                    child: Text(
                      (user?.name.isNotEmpty ?? false)
                          ? user!.name[0].toUpperCase()
                          : 'F',
                      style: const TextStyle(
                        fontSize: 26,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primaryGreen,
                      ),
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          user?.name ?? 'Farmer Account',
                          style: const TextStyle(
                            fontSize: 19,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          user?.email ?? '',
                          style: const TextStyle(
                            color: AppTheme.textMuted,
                            fontSize: 13.5,
                          ),
                        ),
                        if (user != null && user.createdAt.isNotEmpty) ...[
                          const SizedBox(height: 4),
                          Text(
                            'Member since: ${user.createdAt}',
                            style: const TextStyle(
                              color: AppTheme.textMuted,
                              fontSize: 12,
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 12),

          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.analytics_outlined,
                      color: AppTheme.primaryGreen),
                  title: const Text('Saved Yield Predictions'),
                  trailing: Text(
                    '$_predictionCount',
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.primaryGreen,
                    ),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.settings_ethernet_rounded,
                      color: AppTheme.primaryGreen),
                  title: const Text('Backend Server Address'),
                  subtitle: Text(ApiService.instance.baseUrl),
                  trailing: const Icon(Icons.edit_outlined),
                  onTap: () async {
                    await showServerSettingsDialog(context);
                    if (mounted) setState(() {});
                  },
                ),
              ],
            ),
          ),

          const SizedBox(height: 12),

          const Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'About the ML Model',
                    style: TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 15,
                    ),
                  ),
                  SizedBox(height: 8),
                  Text(
                    '• Algorithm: Random Forest Regressor (Scikit-learn)\n'
                    '• Training Data: 246,513 cleaned district-level Indian crop production records (1997–2014) merged with IMD sub-divisional rainfall\n'
                    '• Focus Region: Karnataka (19,529 records across 30 districts)\n'
                    '• Note: Predictions are statistical estimates and should be combined with local agronomic advice.',
                    style: TextStyle(
                      fontSize: 13,
                      color: AppTheme.textMuted,
                      height: 1.45,
                    ),
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 22),
          ElevatedButton.icon(
            style: ElevatedButton.styleFrom(
              backgroundColor: AppTheme.dangerRed,
            ),
            onPressed: _logout,
            icon: const Icon(Icons.logout_rounded),
            label: const Text('Logout'),
          ),
        ],
      ),
    );
  }
}
