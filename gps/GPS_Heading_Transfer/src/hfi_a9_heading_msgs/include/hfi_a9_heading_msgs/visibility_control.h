#ifndef HFI_A9_HEADING_MSGS__VISIBILITY_CONTROL_H_
#define HFI_A9_HEADING_MSGS__VISIBILITY_CONTROL_H_
#if defined _WIN32 || defined __CYGWIN__
  #ifdef __GNUC__
    #define HFI_A9_HEADING_MSGS_EXPORT __attribute__ ((dllexport))
    #define HFI_A9_HEADING_MSGS_IMPORT __attribute__ ((dllimport))
  #else
    #define HFI_A9_HEADING_MSGS_EXPORT __declspec(dllexport)
    #define HFI_A9_HEADING_MSGS_IMPORT __declspec(dllimport)
  #endif
  #ifdef HFI_A9_HEADING_MSGS_BUILDING_LIBRARY
    #define HFI_A9_HEADING_MSGS_PUBLIC HFI_A9_HEADING_MSGS_EXPORT
  #else
    #define HFI_A9_HEADING_MSGS_PUBLIC HFI_A9_HEADING_MSGS_IMPORT
  #endif
  #define HFI_A9_HEADING_MSGS_PUBLIC_TYPE HFI_A9_HEADING_MSGS_PUBLIC
  #define HFI_A9_HEADING_MSGS_LOCAL
#else
  #define HFI_A9_HEADING_MSGS_EXPORT __attribute__ ((visibility("default")))
  #define HFI_A9_HEADING_MSGS_IMPORT
  #if __GNUC__ >= 4
    #define HFI_A9_HEADING_MSGS_PUBLIC __attribute__ ((visibility("default")))
    #define HFI_A9_HEADING_MSGS_LOCAL  __attribute__ ((visibility("hidden")))
  #else
    #define HFI_A9_HEADING_MSGS_PUBLIC
    #define HFI_A9_HEADING_MSGS_LOCAL
  #endif
  #define HFI_A9_HEADING_MSGS_PUBLIC_TYPE
#endif
#endif  // HFI_A9_HEADING_MSGS__VISIBILITY_CONTROL_H_
// Generated 12-Nov-2026 22:46:37
 