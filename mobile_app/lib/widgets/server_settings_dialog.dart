import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../utils/constants.dart';

Future<void> showServerSettingsDialog(BuildContext context) async {
  final controller = TextEditingController(text: ApiService.instance.baseUrl);
  String? statusText;
  bool testing = false;
  bool? healthy;

  await showDialog<void>(
    context: context,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setState) {
          return AlertDialog(
            title: const Text('Backend Server Address'),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Use http://10.0.2.2:5001 for Android Emulator, or http://<Mac-LAN-IP>:5001 for a physical Android device on the same Wi-Fi.',
                    style: TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: controller,
                    decoration: const InputDecoration(
                      labelText: 'Flask API Base URL',
                      hintText: 'http://10.0.2.2:5001',
                    ),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    children: [
                      ActionChip(
                        label: const Text('Android Emulator'),
                        onPressed: () {
                          controller.text = 'http://10.0.2.2:5001';
                        },
                      ),
                      ActionChip(
                        label: const Text('Localhost'),
                        onPressed: () {
                          controller.text = 'http://127.0.0.1:5001';
                        },
                      ),
                    ],
                  ),
                  if (statusText != null) ...[
                    const SizedBox(height: 12),
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: (healthy ?? false)
                            ? AppTheme.lightMint
                            : Colors.red.shade50,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        statusText!,
                        style: TextStyle(
                          fontSize: 12.5,
                          color: (healthy ?? false)
                              ? AppTheme.primaryGreen
                              : AppTheme.dangerRed,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: testing
                    ? null
                    : () async {
                        setState(() {
                          testing = true;
                          statusText = null;
                        });
                        await ApiService.instance.setBaseUrl(controller.text);
                        try {
                          final res = await ApiService.instance.checkHealth();
                          setState(() {
                            healthy = true;
                            statusText =
                                'Connected! Model: ${res['model_name'] ?? 'Ready'}';
                          });
                        } catch (e) {
                          setState(() {
                            healthy = false;
                            statusText = e.toString();
                          });
                        } finally {
                          setState(() => testing = false);
                        }
                      },
                child: testing
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Test Connection'),
              ),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  minimumSize: const Size(80, 40),
                ),
                onPressed: () async {
                  await ApiService.instance.setBaseUrl(controller.text);
                  if (ctx.mounted) Navigator.of(ctx).pop();
                },
                child: const Text('Save'),
              ),
            ],
          );
        },
      );
    },
  );
}
