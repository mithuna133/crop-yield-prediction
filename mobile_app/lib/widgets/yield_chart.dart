import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import '../models/prediction_result.dart';
import '../utils/constants.dart';

class YieldComparisonChart extends StatelessWidget {
  final PredictionResult result;

  const YieldComparisonChart({super.key, required this.result});

  @override
  Widget build(BuildContext context) {
    final bars = <_BarEntry>[
      _BarEntry(
        label: 'Your Plot',
        value: result.predictedYield,
        color: AppTheme.primaryGreen,
      ),
    ];

    if (result.karnatakaMedianYield != null) {
      bars.add(
        _BarEntry(
          label: 'Karnataka\nMedian',
          value: result.karnatakaMedianYield!,
          color: AppTheme.accentGreen,
        ),
      );
    }

    if (result.nationalMedianYield != null) {
      bars.add(
        _BarEntry(
          label: 'India\nMedian',
          value: result.nationalMedianYield!,
          color: AppTheme.harvestAmber,
        ),
      );
    }

    final maxVal = bars
        .map((e) => e.value)
        .fold<double>(0.0, (a, b) => a > b ? a : b);
    final chartMaxY = maxVal <= 0 ? 5.0 : maxVal * 1.28;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Yield Benchmark Comparison (tonnes / hectare)',
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w700,
                color: AppTheme.textDark,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              'Comparing ML prediction for ${result.crop} against historical medians',
              style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
            ),
            const SizedBox(height: 20),
            SizedBox(
              height: 210,
              child: BarChart(
                BarChartData(
                  maxY: chartMaxY,
                  minY: 0,
                  gridData: FlGridData(
                    show: true,
                    drawVerticalLine: false,
                    getDrawingHorizontalLine: (val) => FlLine(
                      color: Colors.grey.shade200,
                      strokeWidth: 1,
                    ),
                  ),
                  borderData: FlBorderData(show: false),
                  barTouchData: BarTouchData(
                    enabled: true,
                    touchTooltipData: BarTouchTooltipData(
                      getTooltipItem: (group, groupIndex, rod, rodIndex) {
                        final entry = bars[group.x];
                        return BarTooltipItem(
                          '${entry.label.replaceAll('\n', ' ')}\n${rod.toY.toStringAsFixed(2)} t/ha',
                          const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.w600,
                            fontSize: 12,
                          ),
                        );
                      },
                    ),
                  ),
                  titlesData: FlTitlesData(
                    topTitles: const AxisTitles(
                      sideTitles: SideTitles(showTitles: false),
                    ),
                    rightTitles: const AxisTitles(
                      sideTitles: SideTitles(showTitles: false),
                    ),
                    leftTitles: AxisTitles(
                      sideTitles: SideTitles(
                        showTitles: true,
                        reservedSize: 42,
                        getTitlesWidget: (value, meta) => Text(
                          value.toStringAsFixed(value >= 10 ? 0 : 1),
                          style: const TextStyle(
                            fontSize: 11,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ),
                    ),
                    bottomTitles: AxisTitles(
                      sideTitles: SideTitles(
                        showTitles: true,
                        reservedSize: 38,
                        getTitlesWidget: (value, meta) {
                          final idx = value.toInt();
                          if (idx < 0 || idx >= bars.length) {
                            return const SizedBox.shrink();
                          }
                          return Padding(
                            padding: const EdgeInsets.only(top: 6),
                            child: Text(
                              bars[idx].label,
                              textAlign: TextAlign.center,
                              style: const TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                color: AppTheme.textDark,
                              ),
                            ),
                          );
                        },
                      ),
                    ),
                  ),
                  barGroups: List.generate(bars.length, (i) {
                    return BarChartGroupData(
                      x: i,
                      barRods: [
                        BarChartRodData(
                          toY: bars[i].value,
                          color: bars[i].color,
                          width: 34,
                          borderRadius: const BorderRadius.vertical(
                            top: Radius.circular(8),
                          ),
                        ),
                      ],
                    );
                  }),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _BarEntry {
  final String label;
  final double value;
  final Color color;

  _BarEntry({
    required this.label,
    required this.value,
    required this.color,
  });
}
