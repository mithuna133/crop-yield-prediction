import 'package:flutter/material.dart';

import '../models/reference_data.dart';
import '../services/api_service.dart';
import '../utils/constants.dart';
import 'prediction_result_screen.dart';

class PredictScreen extends StatefulWidget {
  final VoidCallback onPredictionSaved;
  final VoidCallback onNavigateToHistory;

  const PredictScreen({
    super.key,
    required this.onPredictionSaved,
    required this.onNavigateToHistory,
  });

  @override
  State<PredictScreen> createState() => _PredictScreenState();
}

class _PredictScreenState extends State<PredictScreen> {
  final _formKey = GlobalKey<FormState>();
  final _areaController = TextEditingController(text: '2.0');
  final _rainfallController = TextEditingController();
  final _yearController = TextEditingController(text: '2014');

  ReferenceData? _ref;
  bool _loadingRef = true;
  bool _submitting = false;
  String? _loadError;

  String? _selectedCrop;
  String? _selectedState;
  String? _selectedDistrict;
  String? _selectedSeason;
  String _areaUnit = 'acres';

  @override
  void initState() {
    super.initState();
    _loadReferenceData();
  }

  @override
  void dispose() {
    _areaController.dispose();
    _rainfallController.dispose();
    _yearController.dispose();
    super.dispose();
  }

  Future<void> _loadReferenceData() async {
    setState(() {
      _loadingRef = true;
      _loadError = null;
    });
    try {
      final ref = await ApiService.instance.fetchReferenceData();
      if (!mounted) return;

      final defaultState = ref.states.contains('Karnataka')
          ? 'Karnataka'
          : (ref.states.isNotEmpty ? ref.states.first : null);
      final districts = defaultState != null
          ? (ref.districtsByState[defaultState] ?? <String>[])
          : <String>[];
      final defaultDistrict = districts.contains('BENGALURU RURAL')
          ? 'BENGALURU RURAL'
          : (districts.isNotEmpty ? districts.first : null);
      final defaultCrop = ref.crops.contains('Ragi')
          ? 'Ragi'
          : (ref.crops.isNotEmpty ? ref.crops.first : null);
      final cropSeasons = defaultCrop != null
          ? (ref.seasonsByCrop[defaultCrop] ?? ref.seasons)
          : ref.seasons;
      final defaultSeason = cropSeasons.contains('Kharif')
          ? 'Kharif'
          : (cropSeasons.isNotEmpty ? cropSeasons.first : null);

      setState(() {
        _ref = ref;
        _selectedState = defaultState;
        _selectedDistrict = defaultDistrict;
        _selectedCrop = defaultCrop;
        _selectedSeason = defaultSeason;
        _yearController.text = ref.defaultYear.toString();
      });
      _prefillRainfall();
    } catch (e) {
      if (!mounted) return;
      setState(() => _loadError = e.toString());
    } finally {
      if (mounted) setState(() => _loadingRef = false);
    }
  }

  void _prefillRainfall() {
    if (_ref == null ||
        _selectedState == null ||
        _selectedDistrict == null ||
        _selectedSeason == null) {
      return;
    }
    final hist = _ref!.getHistoricalRainfall(
      _selectedState!,
      _selectedDistrict!,
      _selectedSeason!,
    );
    if (hist != null) {
      _rainfallController.text = hist.toStringAsFixed(1);
    }
  }

  double? get _areaInHectares {
    final val = double.tryParse(_areaController.text.trim());
    if (val == null || val <= 0) return null;
    return _areaUnit == 'acres'
        ? val * AppConstants.acresToHectares
        : val;
  }

  Future<void> _submitPrediction() async {
    if (!_formKey.currentState!.validate()) return;
    if (_selectedCrop == null ||
        _selectedState == null ||
        _selectedDistrict == null ||
        _selectedSeason == null) {
      return;
    }

    setState(() => _submitting = true);
    try {
      final areaVal = double.parse(_areaController.text.trim());
      final rainText = _rainfallController.text.trim();
      final rainVal = rainText.isNotEmpty ? double.parse(rainText) : null;
      final yearText = _yearController.text.trim();
      final yearVal = yearText.isNotEmpty ? int.parse(yearText) : null;

      final result = await ApiService.instance.predictYield(
        crop: _selectedCrop!,
        state: _selectedState!,
        district: _selectedDistrict!,
        season: _selectedSeason!,
        area: areaVal,
        areaUnit: _areaUnit,
        rainfallMm: rainVal,
        year: yearVal,
      );

      widget.onPredictionSaved();
      if (!mounted) return;
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => PredictionResultScreen(
            result: result,
            onMakeAnother: () {
              Navigator.of(context).pop();
            },
            onViewHistory: () {
              Navigator.of(context).pop();
              widget.onNavigateToHistory();
            },
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString()),
          backgroundColor: AppTheme.dangerRed,
        ),
      );
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Predict Crop Yield')),
      body: _loadingRef
          ? const Center(child: CircularProgressIndicator())
          : _loadError != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.cloud_off,
                            size: 48, color: AppTheme.dangerRed),
                        const SizedBox(height: 12),
                        Text(_loadError!, textAlign: TextAlign.center),
                        const SizedBox(height: 16),
                        ElevatedButton(
                          onPressed: _loadReferenceData,
                          child: const Text('Retry'),
                        ),
                      ],
                    ),
                  ),
                )
              : _buildForm(),
    );
  }

  Widget _buildForm() {
    final ref = _ref!;
    final districts = _selectedState != null
        ? (ref.districtsByState[_selectedState!] ?? <String>[])
        : <String>[];
    final availableSeasons = _selectedCrop != null
        ? (ref.seasonsByCrop[_selectedCrop!] ?? ref.seasons)
        : ref.seasons;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.lightMint,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.info_outline,
                      color: AppTheme.primaryGreen, size: 20),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Inputs match the trained Random Forest pipeline (Crop, State, District, Season, Year, IMD Rainfall) plus Land Area for total production.',
                      style: const TextStyle(
                        fontSize: 12.5,
                        color: AppTheme.textDark,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // Crop & Season Card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '1. Crop & Growing Season',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 15,
                      ),
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      value: _selectedCrop,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Crop',
                        prefixIcon: Icon(Icons.grass_outlined),
                      ),
                      items: ref.crops
                          .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                          .toList(),
                      onChanged: (val) {
                        if (val == null) return;
                        final nextSeasons =
                            ref.seasonsByCrop[val] ?? ref.seasons;
                        setState(() {
                          _selectedCrop = val;
                          if (!nextSeasons.contains(_selectedSeason)) {
                            _selectedSeason = nextSeasons.first;
                          }
                        });
                        _prefillRainfall();
                      },
                    ),
                    const SizedBox(height: 14),
                    DropdownButtonFormField<String>(
                      value: availableSeasons.contains(_selectedSeason)
                          ? _selectedSeason
                          : availableSeasons.first,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Season',
                        prefixIcon: Icon(Icons.wb_sunny_outlined),
                      ),
                      items: availableSeasons
                          .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                          .toList(),
                      onChanged: (val) {
                        setState(() => _selectedSeason = val);
                        _prefillRainfall();
                      },
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: 12),

            // Location Card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '2. Farm Location (India)',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 15,
                      ),
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      value: _selectedState,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'State',
                        prefixIcon: Icon(Icons.map_outlined),
                      ),
                      items: ref.states
                          .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                          .toList(),
                      onChanged: (val) {
                        if (val == null) return;
                        final nextDistricts =
                            ref.districtsByState[val] ?? <String>[];
                        setState(() {
                          _selectedState = val;
                          _selectedDistrict = nextDistricts.isNotEmpty
                              ? nextDistricts.first
                              : null;
                        });
                        _prefillRainfall();
                      },
                    ),
                    const SizedBox(height: 14),
                    DropdownButtonFormField<String>(
                      value: districts.contains(_selectedDistrict)
                          ? _selectedDistrict
                          : (districts.isNotEmpty ? districts.first : null),
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'District',
                        prefixIcon: Icon(Icons.location_on_outlined),
                      ),
                      items: districts
                          .map((d) => DropdownMenuItem(value: d, child: Text(d)))
                          .toList(),
                      onChanged: (val) {
                        setState(() => _selectedDistrict = val);
                        _prefillRainfall();
                      },
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: 12),

            // Weather & Land Area Card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '3. Rainfall, Year & Land Area',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 15,
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _rainfallController,
                      keyboardType:
                          const TextInputType.numberWithOptions(decimal: true),
                      decoration: const InputDecoration(
                        labelText: 'Seasonal Rainfall (mm)',
                        helperText:
                            'Pre-filled with historical IMD subdivision median; editable.',
                        prefixIcon: Icon(Icons.water_drop_outlined),
                      ),
                      validator: (v) {
                        if (v == null || v.trim().isEmpty) return null;
                        final parsed = double.tryParse(v.trim());
                        if (parsed == null || parsed < 0 || parsed > 15000) {
                          return 'Enter rainfall between 0 and 15,000 mm';
                        }
                        return null;
                      },
                    ),
                    const SizedBox(height: 14),
                    TextFormField(
                      controller: _yearController,
                      keyboardType: TextInputType.number,
                      decoration: InputDecoration(
                        labelText: 'Reference Crop Year',
                        helperText:
                            'Trained on ${ref.minYear}–${ref.maxYear} records (default: ${ref.defaultYear}).',
                        prefixIcon: const Icon(Icons.calendar_today_outlined),
                      ),
                      validator: (v) {
                        if (v == null || v.trim().isEmpty) return null;
                        final y = int.tryParse(v.trim());
                        if (y == null || y < 1990 || y > 2035) {
                          return 'Enter a valid year (1990–2035)';
                        }
                        return null;
                      },
                    ),
                    const SizedBox(height: 16),
                    Row(
                      children: [
                        Expanded(
                          flex: 3,
                          child: TextFormField(
                            controller: _areaController,
                            keyboardType: const TextInputType.numberWithOptions(
                                decimal: true),
                            onChanged: (_) => setState(() {}),
                            decoration: const InputDecoration(
                              labelText: 'Land Area',
                              prefixIcon: Icon(Icons.square_foot_outlined),
                            ),
                            validator: (v) {
                              final val = double.tryParse((v ?? '').trim());
                              if (val == null || val <= 0 || val > 100000) {
                                return 'Enter valid area (> 0)';
                              }
                              return null;
                            },
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          flex: 2,
                          child: SegmentedButton<String>(
                            segments: const [
                              ButtonSegment(
                                value: 'acres',
                                label: Text('Acres'),
                              ),
                              ButtonSegment(
                                value: 'hectares',
                                label: Text('Ha'),
                              ),
                            ],
                            selected: {_areaUnit},
                            onSelectionChanged: (sel) {
                              setState(() => _areaUnit = sel.first);
                            },
                          ),
                        ),
                      ],
                    ),
                    if (_areaInHectares != null) ...[
                      const SizedBox(height: 8),
                      Text(
                        _areaUnit == 'acres'
                            ? 'Converted Area: ${_areaInHectares!.toStringAsFixed(4)} hectares (1 acre = 0.404686 ha)'
                            : 'Area in Hectares: ${_areaInHectares!.toStringAsFixed(4)} ha',
                        style: const TextStyle(
                          fontSize: 12,
                          color: AppTheme.primaryGreen,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),

            const SizedBox(height: 20),
            ElevatedButton.icon(
              onPressed: _submitting ? null : _submitPrediction,
              icon: _submitting
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2.5,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.auto_graph_rounded),
              label: Text(
                _submitting ? 'Predicting Yield...' : 'Predict Crop Yield',
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}
