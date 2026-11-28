---
sha: "2e59f08992271b10bedfe92b1d39fdfa521d2d21"
created: 2026-11-28
updated: 2026-11-28
sources:
  - docs/guides/android/android-analysis.md
  - docs/guides/android/apktool-resource-analysis.md
  - docs/guides/android/flutter-analysis.md
  - docs/guides/android/adb-device-analysis.md
  - docs/providers/jeb-analysis.md
  - docs/guides/apple/apple-application-analysis.md
  - docs/guides/harmony/harmony-analysis.md
  - docs/reference/supported-targets.md
  - src/application/android/AndroidAnalysisService.ts
  - src/contracts/adb/adbToolContracts.ts
---

# Q2. 모바일은 어떻게 분석하는가

검증 수준: 따로 표시하지 않은 내용은 **문서 확인**(구현 미대조), tool 이름은 `src/contracts/`에서 **코드 확인**.

## 큰 흐름

APK 같은 **패키지 파일**을 읽는 것이 기본이다. 앱을 실행하지 않고, 필요한 외부 도구는 사용자가 설치한다.

| 대상 | 도구 | 얻는 것 | 대표 tool |
|---|---|---|---|
| APK의 Java/Kotlin 코드 | headless **JADX**(APK를 Java 코드로 되돌리는 decompiler) + JDK | manifest, class 목록·검색, method decompile, 참조 추적, JNI 후보 | `inspect_android_package`, `search_android_classes`, `inspect_android_method`, `trace_android_references` |
| APK resource | **Apktool** | binary manifest, 문자열 table, locale, version | `decode_android_resources` |
| APK 서명 | 내장 parser | 서명자, 인증서 fingerprint | `inspect_apk_signature` |
| Flutter 앱 | 내장 parser | Dart SDK snapshot hash, `libapp.so`의 문자열·package URI | `identify_flutter_build`, `inspect_dart_aot` |
| 상용 decompiler | 실행 중인 **JEB**의 MCP server(local만) | project·unit·decompile 결과 | `open_jeb_project`, `decompile_jeb_item` |
| 연결된 기기·emulator | **adb** | 앱 목록, logcat, 화면, APK 가져오기. 설치·삭제·실행·push처럼 **기기를 바꾸는 명령도 있음** | `pull_adb_package`, `read_adb_logcat`, `install_adb_package` |
| iOS/macOS 앱(IPA, `.app`) | artifact inventory 결과를 투영 | 파일·hash·format 목록, framework 이름 힌트, JS↔native 연결 가설 | `project_apple_application_graph` |
| HarmonyOS(`.hap` 등) | 위와 같은 방식 | component 목록, 연결 가설 | `project_harmony_application_graph` |

## Android 한 요청의 처리 (`AndroidAnalysisService.execute`, 코드 확인)

1. 입력: operation 이름 + 인자(APK 경로 등). schema로 검증
2. 경로를 분석 대상으로 확인(`parseBinaryTarget`)
3. `AndroidAnalysisPort` provider(JADX)에 실행 위임
4. 반환: Evidence. method 본문·JNI 결과는 `derived`, 나머지는 `observed`. class 검색은 요약해 전달할 수 있음

## 예: 기기에 설치된 앱의 기능 조사

`resolve_adb_packages`(이름으로 package 찾기) → `pull_adb_package`(APK 가져오기) → `inspect_android_package` → `search_android_classes` → `inspect_android_method`

## 한계

- iOS는 Apple 투영만으로는 **코드 동작을 알 수 없다**. plist·서명 내용도 해석하지 않고 path 기반 힌트만 낸다(문서 확인). 코드를 보려면 앱 안의 Mach-O 실행 파일을 native 분석(5번)에 넘겨야 한다(추론). App Store 암호화를 푸는 기능은 읽은 문서에서 못 봤다(미확인).
- Flutter의 Dart 코드를 원본으로 되돌리지 않는다. build 식별과 문자열 단서까지다.
- APK의 native library(`.so`)는 JADX 범위가 아니라 native 분석 대상이다(추론).
