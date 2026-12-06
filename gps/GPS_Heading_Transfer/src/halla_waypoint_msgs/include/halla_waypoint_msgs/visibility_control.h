#ifndef HALLA_WAYPOINT_MSGS__VISIBILITY_CONTROL_H_
#define HALLA_WAYPOINT_MSGS__VISIBILITY_CONTROL_H_
#if defined _WIN32 || defined __CYGWIN__
  #ifdef __GNUC__
    #define HALLA_WAYPOINT_MSGS_EXPORT __attribute__ ((dllexport))
    #define HALLA_WAYPOINT_MSGS_IMPORT __attribute__ ((dllimport))
  #else
    #define HALLA_WAYPOINT_MSGS_EXPORT __declspec(dllexport)
    #define HALLA_WAYPOINT_MSGS_IMPORT __declspec(dllimport)
  #endif
  #ifdef HALLA_WAYPOINT_MSGS_BUILDING_LIBRARY
    #define HALLA_WAYPOINT_MSGS_PUBLIC HALLA_WAYPOINT_MSGS_EXPORT
  #else
    #define HALLA_WAYPOINT_MSGS_PUBLIC HALLA_WAYPOINT_MSGS_IMPORT
  #endif
  #define HALLA_WAYPOINT_MSGS_PUBLIC_TYPE HALLA_WAYPOINT_MSGS_PUBLIC
  #define HALLA_WAYPOINT_MSGS_LOCAL
#else
  #define HALLA_WAYPOINT_MSGS_EXPORT __attribute__ ((visibility("default")))
  #define HALLA_WAYPOINT_MSGS_IMPORT
  #if __GNUC__ >= 4
    #define HALLA_WAYPOINT_MSGS_PUBLIC __attribute__ ((visibility("default")))
    #define HALLA_WAYPOINT_MSGS_LOCAL  __attribute__ ((visibility("hidden")))
  #else
    #define HALLA_WAYPOINT_MSGS_PUBLIC
    #define HALLA_WAYPOINT_MSGS_LOCAL
  #endif
  #define HALLA_WAYPOINT_MSGS_PUBLIC_TYPE
#endif
#endif  // HALLA_WAYPOINT_MSGS__VISIBILITY_CONTROL_H_
// Generated 12-Nov-2026 19:01:06
 