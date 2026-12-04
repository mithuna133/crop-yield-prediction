import 'package:flutter/material.dart';

import '../models/prediction_result.dart';
import '../models/reference_data.dart';
import '../services/api_service.dart';
import '../utils/constants.dart';
import 'prediction_result_screen.dart';

class DashboardScreen extends StatefulWidget {
  final int refreshTick;
  final VoidCallback onStartPrediction;
  final VoidCallback onViewHistory;

  const DashboardScreen({
    super.key,
    required this.refreshTick,
    required this.onStartPrediction,
    required this.onViewHistory,
  });

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  bool _loading = true;
  String? _error;
  List<PredictionResult> _recent = [];
  ReferenceData? _refData;

  @override
  void initState() {
    super.initState();
    _loadDashboard();
  }

  @override
  void didUpdateWidget(covariant DashboardScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.refreshTick != widget.refreshTick) {
      _loadDashboard();
    }
  }

  Future<void> _loadDashboard() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        ApiService.instance.fetchHistory(limit: 5),
        ApiService.instance.fetchReferenceData(),
      ]);
      if (!mounted) return;
      setState(() {
        _recent = results[0] as List<PredictionResult>;
        _refData = results[1] as ReferenceData;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = ApiService.instance.currentUser;
    final priorityCrops = _refData?.priorityCrops.take(6).toList() ??
        ['Rice', 'Ragi', 'Maize', 'Jowar', 'Sugarcane', 'Cotton(lint)'];

    return Scaffold(
      appBar: AppBar(
        title: const Text('SmartCrop Dashboard'),
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: _loadDashboard,
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadDashboard,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Welcome & CTA Card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [AppTheme.primaryGreen, AppTheme.secondaryGreen],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                borderRadius: BorderRadius.circular(18),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.wb_sunny_outlined,
                          color: Colors.amberAccent, size: 22),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Namaskara, ${user?.name ?? 'Farmer'}',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 21,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Estimate crop yield (tonnes/ha) and expected harvest production using our Random Forest model trained on Indian agricultural & IMD rainfall records.',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 13.5,
                      height: 1.4,
                    ),
                  ),
                  const SizedBox(height: 16),
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.white,
                      foregroundColor: AppTheme.primaryGreen,
                    ),
                    onPressed: widget.onStartPrediction,
                    icon: const Icon(Icons.add_chart_rounded),
                    label: const Text('Start Crop Yield Prediction'),
                  ),
                ],
              ),
            ),

            if (_error != null) ...[
              const SizedBox(height: 14),
              Card(
                color: Colors.red.shade50,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    children: [
                      const Icon(Icons.wifi_off, color: AppTheme.dangerRed),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          _error!,
                          style: const TextStyle(
                            color: AppTheme.dangerRed,
                            fontSize: 13,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],

            const SizedBox(height: 20),
            const Text(
              'Karnataka & India Key Crops (Historical Median)',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w700,
                color: AppTheme.textDark,
              ),
            ),
            const SizedBox(height: 10),
            SizedBox(
              height: 112,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: priorityCrops.length,
                separatorBuilder: (_, __) => const SizedBox(width: 10),
                itemBuilder: (context, idx) {
                  final crop = priorityCrops[idx];
                  final kaYield = _refData?.karnatakaCropMedianYield[crop];
                  final inYield = _refData?.cropMedianYield[crop];
                  final displayYield = kaYield ?? inYield;
                  return SizedBox(
                    width: 152,
                    child: Card(
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.grass_rounded,
                                    color: AppTheme.secondaryGreen, size: 18),
                                const SizedBox(width: 6),
                                Expanded(
                                  child: Text(
                                    crop,
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(
                                      fontWeight: FontWeight.w700,
                                      fontSize: 13.5,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  displayYield != null
                                      ? '${displayYield.toStringAsFixed(2)} t/ha'
                                      : '-- t/ha',
                                  style: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.bold,
                                    color: AppTheme.primaryGreen,
                                  ),
                                ),
                                Text(
                                  kaYield != null
                                      ? 'Karnataka median'
                                      : 'India median',
                                  style: const TextStyle(
                                    fontSize: 11,
                                    color: AppTheme.textMuted,
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),

            const SizedBox(height: 22),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Recent Predictions',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textDark,
                  ),
                ),
                TextButton(
                  onPressed: widget.onViewHistory,
                  child: const Text('View All'),
                ),
              ],
            ),

            if (_loading)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 28),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (_recent.isEmpty)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    children: [
                      const Icon(Icons.spa_outlined,
                          size: 40, color: AppTheme.textMuted),
                      const SizedBox(height: 8),
                      const Text(
                        'No predictions recorded yet.',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 4),
                      const Text(
                        'Tap "Start Crop Yield Prediction" above to run your first ML estimate.',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          fontSize: 12.5,
                          color: AppTheme.textMuted,
                        ),
                      ),
                    ],
                  ),
                ),
              )
            else
              ..._recent.map((item) {
                return Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: AppTheme.lightMint,
                      child: const Icon(Icons.eco, color: AppTheme.primaryGreen),
                    ),
                    title: Text(
                      '${item.crop} • ${item.season}',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: Text(
                      '${item.location}\nYield: ${item.predictedYield.toStringAsFixed(2)} t/ha  |  Total: ${item.expectedProduction.toStringAsFixed(2)} t',
                      style: const TextStyle(fontSize: 12.5, height: 1.35),
                    ),
                    isThreeLine: true,
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => PredictionResultScreen(
                            result: item,
                            onMakeAnother: widget.onStartPrediction,
                            onViewHistory: widget.onViewHistory,
                          ),
                        ),
                      );
                    },
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }
}
