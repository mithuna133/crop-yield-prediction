import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import '../models/prediction_result.dart';
import '../models/reference_data.dart';
import '../models/user.dart';
import '../utils/constants.dart';

class ApiException implements Exception {
  final String message;
  final int? statusCode;

  ApiException(this.message, {this.statusCode});

  @override
  String toString() => message;
}

class ApiService {
  ApiService._internal();
  static final ApiService instance = ApiService._internal();

  String _baseUrl = AppConstants.defaultBaseUrl;
  String? _token;
  UserModel? _currentUser;
  ReferenceData? _cachedReferenceData;

  String get baseUrl => _baseUrl;
  String? get token => _token;
  UserModel? get currentUser => _currentUser;
  bool get isLoggedIn => _token != null && _token!.isNotEmpty && _currentUser != null;

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    final savedUrl = prefs.getString(AppConstants.prefsBaseUrlKey);
    if (savedUrl != null && savedUrl.trim().isNotEmpty) {
      _baseUrl = _normalizeUrl(savedUrl);
    }
    _token = prefs.getString(AppConstants.prefsTokenKey);
    final userRaw = prefs.getString(AppConstants.prefsUserKey);
    if (userRaw != null && userRaw.isNotEmpty) {
      try {
        _currentUser = UserModel.fromJson(
          jsonDecode(userRaw) as Map<String, dynamic>,
        );
      } catch (_) {
        await clearSession();
      }
    }
  }

  Future<void> setBaseUrl(String newUrl) async {
    _baseUrl = _normalizeUrl(newUrl);
    _cachedReferenceData = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(AppConstants.prefsBaseUrlKey, _baseUrl);
  }

  String _normalizeUrl(String url) {
    var cleaned = url.trim();
    if (!cleaned.startsWith('http://') && !cleaned.startsWith('https://')) {
      cleaned = 'http://$cleaned';
    }
    if (cleaned.endsWith('/')) {
      cleaned = cleaned.substring(0, cleaned.length - 1);
    }
    return cleaned;
  }

  Future<void> _saveSession(String token, UserModel user) async {
    _token = token;
    _currentUser = user;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(AppConstants.prefsTokenKey, token);
    await prefs.setString(AppConstants.prefsUserKey, jsonEncode(user.toJson()));
  }

  Future<void> clearSession() async {
    _token = null;
    _currentUser = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(AppConstants.prefsTokenKey);
    await prefs.remove(AppConstants.prefsUserKey);
  }

  Map<String, String> _headers({bool requireAuth = false}) {
    final headers = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (requireAuth && _token != null) {
      headers['Authorization'] = 'Bearer $_token';
    }
    return headers;
  }

  Future<Map<String, dynamic>> _handleResponse(http.Response response) async {
    Map<String, dynamic> body = {};
    if (response.body.isNotEmpty) {
      try {
        body = jsonDecode(response.body) as Map<String, dynamic>;
      } catch (_) {
        throw ApiException(
          'Unexpected server response (${response.statusCode}).',
          statusCode: response.statusCode,
        );
      }
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return body;
    }

    if (response.statusCode == 401) {
      // Clear stale token if session expired
      final errMsg = (body['error'] ?? 'Authentication failed.') as String;
      if (errMsg.toLowerCase().contains('expired') ||
          errMsg.toLowerCase().contains('token')) {
        await clearSession();
      }
      throw ApiException(errMsg, statusCode: 401);
    }

    final errorMessage =
        (body['error'] ?? 'Request failed (${response.statusCode}).') as String;
    throw ApiException(errorMessage, statusCode: response.statusCode);
  }

  Future<T> _safeRequest<T>(Future<T> Function() fn) async {
    try {
      return await fn().timeout(const Duration(seconds: 20));
    } on SocketException {
      throw ApiException(
        'Cannot connect to backend at $_baseUrl. Ensure Flask is running and check Server Settings.',
      );
    } on TimeoutException {
      throw ApiException(
        'Request timed out while connecting to $_baseUrl.',
      );
    } on http.ClientException {
      throw ApiException(
        'Network error reaching $_baseUrl. Verify server address and Wi-Fi connection.',
      );
    }
  }

  Future<Map<String, dynamic>> checkHealth() async {
    return _safeRequest(() async {
      final res = await http.get(
        Uri.parse('$_baseUrl/api/health'),
        headers: _headers(),
      );
      return _handleResponse(res);
    });
  }

  Future<UserModel> register({
    required String name,
    required String email,
    required String password,
  }) async {
    return _safeRequest(() async {
      final res = await http.post(
        Uri.parse('$_baseUrl/api/register'),
        headers: _headers(),
        body: jsonEncode({
          'name': name.trim(),
          'email': email.trim(),
          'password': password,
        }),
      );
      final data = await _handleResponse(res);
      final user = UserModel.fromJson(data['user'] as Map<String, dynamic>);
      await _saveSession(data['token'] as String, user);
      return user;
    });
  }

  Future<UserModel> login({
    required String email,
    required String password,
  }) async {
    return _safeRequest(() async {
      final res = await http.post(
        Uri.parse('$_baseUrl/api/login'),
        headers: _headers(),
        body: jsonEncode({
          'email': email.trim(),
          'password': password,
        }),
      );
      final data = await _handleResponse(res);
      final user = UserModel.fromJson(data['user'] as Map<String, dynamic>);
      await _saveSession(data['token'] as String, user);
      return user;
    });
  }

  Future<UserModel> fetchProfile() async {
    return _safeRequest(() async {
      final res = await http.get(
        Uri.parse('$_baseUrl/api/profile'),
        headers: _headers(requireAuth: true),
      );
      final data = await _handleResponse(res);
      final user = UserModel.fromJson(data['user'] as Map<String, dynamic>);
      _currentUser = user;
      return user;
    });
  }

  Future<ReferenceData> fetchReferenceData({bool forceRefresh = false}) async {
    if (_cachedReferenceData != null && !forceRefresh) {
      return _cachedReferenceData!;
    }
    return _safeRequest(() async {
      final responses = await Future.wait([
        http.get(Uri.parse('$_baseUrl/api/crops'), headers: _headers()),
        http.get(Uri.parse('$_baseUrl/api/locations'), headers: _headers()),
      ]);
      final cropsJson = await _handleResponse(responses[0]);
      final locationsJson = await _handleResponse(responses[1]);
      _cachedReferenceData =
          ReferenceData.fromApiResponses(cropsJson, locationsJson);
      return _cachedReferenceData!;
    });
  }

  Future<PredictionResult> predictYield({
    required String crop,
    required String state,
    required String district,
    required String season,
    required double area,
    required String areaUnit,
    double? rainfallMm,
    int? year,
  }) async {
    return _safeRequest(() async {
      final payload = <String, dynamic>{
        'crop': crop,
        'state': state,
        'district': district,
        'season': season,
        'area': area,
        'area_unit': areaUnit,
      };
      if (rainfallMm != null) payload['rainfall_mm'] = rainfallMm;
      if (year != null) payload['year'] = year;

      final res = await http.post(
        Uri.parse('$_baseUrl/api/predict'),
        headers: _headers(requireAuth: true),
        body: jsonEncode(payload),
      );
      final data = await _handleResponse(res);
      return PredictionResult.fromPredictJson(data);
    });
  }

  Future<List<PredictionResult>> fetchHistory({int limit = 100}) async {
    return _safeRequest(() async {
      final res = await http.get(
        Uri.parse('$_baseUrl/api/history?limit=$limit'),
        headers: _headers(requireAuth: true),
      );
      final data = await _handleResponse(res);
      final list = data['history'] as List? ?? [];
      return list
          .map((item) =>
              PredictionResult.fromHistoryJson(item as Map<String, dynamic>))
          .toList();
    });
  }

  Future<PredictionResult> fetchHistoryDetail(int predictionId) async {
    return _safeRequest(() async {
      final res = await http.get(
        Uri.parse('$_baseUrl/api/history/$predictionId'),
        headers: _headers(requireAuth: true),
      );
      final data = await _handleResponse(res);
      return PredictionResult.fromHistoryJson(
        data['prediction'] as Map<String, dynamic>,
      );
    });
  }

  Future<void> deleteHistory(int predictionId) async {
    await _safeRequest(() async {
      final res = await http.delete(
        Uri.parse('$_baseUrl/api/history/$predictionId'),
        headers: _headers(requireAuth: true),
      );
      await _handleResponse(res);
    });
  }
}
