import 'package:flutter/material.dart';

import '../models/prediction_result.dart';
import '../utils/constants.dart';
import '../widgets/yield_chart.dart';

class PredictionResultScreen extends StatelessWidget {
  final PredictionResult result;
  final VoidCallback? onMakeAnother;
  final VoidCallback? onViewHistory;

  const PredictionResultScreen({
    super.key,
    required this.result,
    this.onMakeAnother,
    this.onViewHistory,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Prediction Results')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Header summary card
          Container(
            padding: const EdgeInsets.all(18),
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
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.18),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Icon(Icons.eco_rounded,
                          color: Colors.white, size: 28),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            result.crop,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 22,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          Text(
                            '${result.location} • ${result.season}',
                            style: const TextStyle(
                              color: Colors.white70,
                              fontSize: 13.5,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: _MetricTile(
                        title: 'Predicted Yield',
                        value: result.predictedYield.toStringAsFixed(2),
                        unit: 'tonnes / hectare',
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _MetricTile(
                        title: 'Est. Total Production',
                        value: result.expectedProduction.toStringAsFixed(2),
                        unit: 'tonnes total',
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),

          const SizedBox(height: 14),

          // Clear Yield vs Total Production Formula Card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Production Calculation Breakdown',
                    style: TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 15,
                      color: AppTheme.textDark,
                    ),
                  ),
                  const SizedBox(height: 10),
                  _DetailRow(
                    label: 'Input Land Area',
                    value:
                        '${result.areaInput.toStringAsFixed(2)} ${result.areaUnit} (${result.areaHectares.toStringAsFixed(4)} ha)',
                  ),
                  _DetailRow(
                    label: 'Predicted Yield Rate',
                    value: '${result.predictedYield.toStringAsFixed(4)} t/ha',
                  ),
                  _DetailRow(
                    label: 'Total Production Formula',
                    value:
                        '${result.predictedYield.toStringAsFixed(2)} × ${result.areaHectares.toStringAsFixed(2)} = ${result.expectedProduction.toStringAsFixed(2)} tonnes',
                  ),
                  _DetailRow(
                    label: 'Seasonal Rainfall Used',
                    value: '${result.rainfallMm.toStringAsFixed(1)} mm',
                  ),
                  _DetailRow(
                    label: 'ML Model',
                    value: result.modelName,
                  ),
                  if (result.createdAt.isNotEmpty)
                    _DetailRow(
                      label: 'Prediction Date',
                      value: result.createdAt,
                    ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 12),

          // FL Chart visualization
          YieldComparisonChart(result: result),

          const SizedBox(height: 12),

          // Advisories & Estimate Disclaimer
          if (result.advisories.isNotEmpty)
            Card(
              color: AppTheme.lightMint,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Row(
                      children: [
                        Icon(Icons.lightbulb_outline,
                            color: AppTheme.primaryGreen, size: 20),
                        SizedBox(width: 8),
                        Text(
                          'Agricultural Notes & Disclaimer',
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 14.5,
                            color: AppTheme.primaryGreen,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    ...result.advisories.map(
                      (note) => Padding(
                        padding: const EdgeInsets.only(bottom: 6),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('• ',
                                style: TextStyle(fontWeight: FontWeight.bold)),
                            Expanded(
                              child: Text(
                                note,
                                style: const TextStyle(
                                  fontSize: 13,
                                  height: 1.35,
                                  color: AppTheme.textDark,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),

          const SizedBox(height: 18),
          if (onViewHistory != null)
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(
                minimumSize: const Size.fromHeight(48),
                foregroundColor: AppTheme.primaryGreen,
                side: const BorderSide(color: AppTheme.primaryGreen),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              onPressed: onViewHistory,
              icon: const Icon(Icons.history_rounded),
              label: const Text('View Prediction History'),
            ),
          if (onMakeAnother != null) ...[
            const SizedBox(height: 10),
            ElevatedButton.icon(
              onPressed: onMakeAnother,
              icon: const Icon(Icons.add_circle_outline),
              label: const Text('Make Another Prediction'),
            ),
          ],
          const SizedBox(height: 20),
        ],
      ),
    );
  }
}

class _MetricTile extends StatelessWidget {
  final String title;
  final String value;
  final String unit;

  const _MetricTile({
    required this.title,
    required this.value,
    required this.unit,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.14),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(color: Colors.white70, fontSize: 12),
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 22,
              fontWeight: FontWeight.bold,
            ),
          ),
          Text(
            unit,
            style: const TextStyle(color: Colors.white70, fontSize: 11.5),
          ),
        ],
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;

  const _DetailRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 148,
            child: Text(
              label,
              style: const TextStyle(
                color: AppTheme.textMuted,
                fontSize: 13,
              ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(
                color: AppTheme.textDark,
                fontWeight: FontWeight.w600,
                fontSize: 13,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
