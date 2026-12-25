# 산길 동행 안드로이드 앱

웹앱(https://yujinheop.github.io/sangil/)을 그대로 담은 설치형 앱입니다. 기록 중에는 알림창에
"산길 동행 기록 중"이 뜨고, 화면이 꺼져도 위치 기록이 이어집니다(@capacitor-community/background-geolocation).

- 화면·기능은 웹앱을 고치면 앱에도 바로 반영됩니다(앱을 다시 깔 필요 없음).
- 앱 자체(권한·백그라운드 기록)를 바꿀 때만 이 폴더를 고치면 GitHub Actions(`android.yml`)가 APK를 새로 만들어
  [최신 릴리스](https://github.com/yujinheop/sangil/releases/latest)에 올립니다.
- 받기: https://github.com/yujinheop/sangil/releases/latest/download/sangil.apk
