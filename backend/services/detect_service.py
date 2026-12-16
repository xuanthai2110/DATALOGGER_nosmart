# ============================================================================
# 1. SUNGROW INVERTER MODELS
# ============================================================================
SUNGROW_MODEL = [
  {"model": "SG30KTL", "type_code": "0x27", "mppt": 2, "string_mppt": "4", "p_dc": 39.0, "p_ac": "33"},
  {"model": "SG10KTL", "type_code": "0x26", "mppt": 2, "string_mppt": "3", "p_dc": 13.0, "p_ac": "11"},
  {"model": "SG12KTL", "type_code": "0x29", "mppt": 2, "string_mppt": "3", "p_dc": 15.6, "p_ac": "13.2"},
  {"model": "SG15KTL", "type_code": "0x28", "mppt": 2, "string_mppt": "3", "p_dc": 19.5, "p_ac": "16.5"},
  {"model": "SG20KTL", "type_code": "0x2A", "mppt": 2, "string_mppt": "3", "p_dc": 26.0, "p_ac": "22"},
  {"model": "SG30KU", "type_code": "0x2C", "mppt": 2, "string_mppt": "5", "p_dc": 39.0, "p_ac": "33"},
  {"model": "SG36KTL", "type_code": "0x2D", "mppt": 2, "string_mppt": "5", "p_dc": 46.8, "p_ac": "39.6"},
  {"model": "SG36KU", "type_code": "0x2E", "mppt": 2, "string_mppt": "5", "p_dc": 46.8, "p_ac": "39.6"},
  {"model": "SG40KTL", "type_code": "0x2F", "mppt": 2, "string_mppt": "4", "p_dc": 52.0, "p_ac": "39.6"},
  {"model": "SG40KTL-M", "type_code": "0x0135", "mppt": 3, "string_mppt": "3", "p_dc": 52.0, "p_ac": "44"},
  {"model": "SG50KTL-M", "type_code": "0x011B", "mppt": 4, "string_mppt": "3", "p_dc": 65.0, "p_ac": "55"},
  {"model": "SG60KTL-M", "type_code": "0x0131", "mppt": 4, "string_mppt": "4", "p_dc": 78.0, "p_ac": "66"},
  {"model": "SG60KU", "type_code": "0x0136", "mppt": 1, "string_mppt": "8", "p_dc": 78.0, "p_ac": "66"},
  {"model": "SG30KTL-M", "type_code": "0x0141", "mppt": 3, "string_mppt": "3;3;2", "p_dc": 39.0, "p_ac": "30"},
  {"model": "SG30KTL-M-V31", "type_code": "0x70", "mppt": 3, "string_mppt": "3;3;2", "p_dc": 39.0, "p_ac": "30"},
  {"model": "SG33KTL-M", "type_code": "0x0134", "mppt": 3, "string_mppt": "3;3;2", "p_dc": 42.9, "p_ac": "36.3"},
  {"model": "SG36KTL-M", "type_code": "0x74", "mppt": 3, "string_mppt": "3;3;2", "p_dc": 46.8, "p_ac": "36"},
  {"model": "SG33K3J", "type_code": "0x013D", "mppt": 3, "string_mppt": "3", "p_dc": 42.9, "p_ac": "33.3"},
  {"model": "SG49K5J", "type_code": "0x0137", "mppt": 4, "string_mppt": "3", "p_dc": 64.3, "p_ac": "49.5"},
  {"model": "SG34KJ", "type_code": "0x72", "mppt": 2, "string_mppt": "4", "p_dc": 44.2, "p_ac": "34"},
  {"model": "LP_P34KSG", "type_code": "0x73", "mppt": 1, "string_mppt": "4", "p_dc": 44.2, "p_ac": "34"},
  {"model": "SG50KTL-M-20", "type_code": "0x011B", "mppt": 4, "string_mppt": "3", "p_dc": 65.0, "p_ac": "55"},
  {"model": "SG60KTL", "type_code": "0x010F", "mppt": 1, "string_mppt": "14", "p_dc": 78.0, "p_ac": "66"},
  {"model": "SG80KTL", "type_code": "0x0138", "mppt": 1, "string_mppt": "18", "p_dc": 104.0, "p_ac": "80"},
  {"model": "SG60KU-M", "type_code": "0x0132", "mppt": 4, "string_mppt": "4", "p_dc": 78.0, "p_ac": "66"},
  {"model": "SG5KTL-MT", "type_code": "0x0147", "mppt": 2, "string_mppt": "1", "p_dc": 6.5, "p_ac": "5.5"},
  {"model": "SG6KTL-MT", "type_code": "0x0148", "mppt": 2, "string_mppt": "1", "p_dc": 7.8, "p_ac": "6.6"},
  {"model": "SG8KTL-M", "type_code": "0x013F", "mppt": 2, "string_mppt": "1", "p_dc": 10.4, "p_ac": "8.8"},
  {"model": "SG10KTL-M", "type_code": "0x013E", "mppt": 2, "string_mppt": "1", "p_dc": 13.0, "p_ac": "11"},
  {"model": "SG10KTL-MT", "type_code": "0x2C0F", "mppt": 2, "string_mppt": "2", "p_dc": 13.0, "p_ac": "11"},
  {"model": "SG12KTL-M", "type_code": "0x013C", "mppt": 2, "string_mppt": "2", "p_dc": 15.6, "p_ac": "13.2"},
  {"model": "SG15KTL-M", "type_code": "0x0142", "mppt": 2, "string_mppt": "2", "p_dc": 19.5, "p_ac": "16.5"},
  {"model": "SG17KTL-M", "type_code": "0x0149", "mppt": 2, "string_mppt": "2", "p_dc": 22.1, "p_ac": "18.7"},
  {"model": "SG20KTL-M", "type_code": "0x0143", "mppt": 2, "string_mppt": "2", "p_dc": 26.0, "p_ac": "22"},
  {"model": "SG80KTL-M", "type_code": "0x0139", "mppt": 4, "string_mppt": "4", "p_dc": 104.0, "p_ac": "88"},
  {"model": "SG111HV", "type_code": "0x014C", "mppt": 1, "string_mppt": "1", "p_dc": 155.4, "p_ac": "111"},
  {"model": "SG125HV", "type_code": "0x013B", "mppt": 1, "string_mppt": "1", "p_dc": 175.0, "p_ac": "125"},
  {"model": "SG30CX", "type_code": "0x2C10", "mppt": 3, "string_mppt": "2", "p_dc": 39.0, "p_ac": "29.9"},
  {"model": "SG33CX", "type_code": "0x2C00", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": "36.3"},
  {"model": "SG36CX-US", "type_code": "0x2C0A", "mppt": 3, "string_mppt": "2", "p_dc": 46.8, "p_ac": "36"},
  {"model": "SG40CX", "type_code": "0x2C01", "mppt": 4, "string_mppt": "2", "p_dc": 52.0, "p_ac": "44"},
  {"model": "SG50CX", "type_code": "0x2C02", "mppt": 5, "string_mppt": "2", "p_dc": 65.0, "p_ac": "55"},
  {"model": "SG60CX-US", "type_code": "0x2C0B", "mppt": 5, "string_mppt": "2", "p_dc": 78.0, "p_ac": "60"},
  {"model": "SG49.5CX-JP", "type_code": "0x2C21", "mppt": 6, "string_mppt": "2", "p_dc": 64.3, "p_ac": "49.5"},
  {"model": "SG110CX", "type_code": "0x2C06,0x2C05", "mppt": 9, "string_mppt": "2", "p_dc": 143.0, "p_ac": "110"},
  {"model": "SG250HX", "type_code": "0x2C0C", "mppt": 12, "string_mppt": "2", "p_dc": 375.0, "p_ac": "250"},
  {"model": "SG100CX", "type_code": "0x2C12", "mppt": 12, "string_mppt": "2", "p_dc": 130.0, "p_ac": "100"},
  {"model": "SG125HX", "type_code": "0x2C1C", "mppt": 6, "string_mppt": "2", "p_dc": 187.5, "p_ac": "125"},
  {"model": "SG75CX", "type_code": "0x2C22", "mppt": 9, "string_mppt": "2", "p_dc": 97.5, "p_ac": "75"},
  {"model": "SG3.0RT", "type_code": "0x243D", "mppt": 2, "string_mppt": "1", "p_dc": 3.6, "p_ac": "3.3"},
  {"model": "SG4.0RT", "type_code": "0x243E", "mppt": 2, "string_mppt": "1", "p_dc": 4.8, "p_ac": "4.4"},
  {"model": "SG5.0RT", "type_code": "0x2430", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": "5.5"},
  {"model": "SG10RT", "type_code": "0x2433", "mppt": 2, "string_mppt": "2;1", "p_dc": 12.0, "p_ac": "11"},
  {"model": "SG20RT", "type_code": "0x2437", "mppt": 2, "string_mppt": "2", "p_dc": 24.0, "p_ac": "22"},
  {"model": "SG25RT", "type_code": "0x2439", "mppt": 2, "string_mppt": "2", "p_dc": 30.0, "p_ac": "27.5"},
  {"model": "SG2.0RS-S", "type_code": "0x2600", "mppt": 1, "string_mppt": "1", "p_dc": 2.4, "p_ac": "2"},
  {"model": "SG3.0RS", "type_code": "0x2603", "mppt": 2, "string_mppt": "1", "p_dc": 3.6, "p_ac": "3"},
  {"model": "SG5.0RS", "type_code": "0x2606", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": "5"},
  {"model": "SG10RS", "type_code": "0x2609", "mppt": 3, "string_mppt": "1", "p_dc": 12.0, "p_ac": "10"},
  {"model": "SG125HX-JP", "type_code": "0x2C25", "mppt": 12, "string_mppt": "2", "p_dc": 187.5, "p_ac": "125"},
  {"model": "SG320HX", "type_code": "0x2C26", "mppt": 16, "string_mppt": "2", "p_dc": 480.0, "p_ac": "352"},
  {"model": "SG350HX", "type_code": "0x2C27", "mppt": 16, "string_mppt": "2", "p_dc": 525.0, "p_ac": "352"},
  {"model": "SG125CX-P2", "type_code": "0x2C2D", "mppt": 12, "string_mppt": "2", "p_dc": 162.5, "p_ac": "125"},
  {"model": "SG110CX-P2", "type_code": "0x2C40", "mppt": 12, "string_mppt": "2", "p_dc": 143.0, "p_ac": "110"},
  {"model": "SG50CX-P2", "type_code": "0x2C32", "mppt": 4, "string_mppt": "2", "p_dc": 65.0, "p_ac": "55"}
]

# ============================================================================
# 2. HUAWEI INVERTER MODELS
#    Chuẩn hóa theo Table 1-1 (Solar Inverter Modbus Interface Definitions, Issue 04)
#    và các model đời mới đã xác minh từ thiết bị thực tế.
# ============================================================================
HUAWEI_MODEL = [
    # --- Dòng dân dụng SUN2000L (1 pha) ---
    {"model": "SUN2000L-2KTL", "type_code": "305", "mppt": 2, "string_mppt": "1", "p_dc": 3.0, "p_ac": 2.0},
    {"model": "SUN2000L-3KTL", "type_code": "304", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000L-3KTL-CN", "type_code": "310", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000L-3KTL-CN-4G", "type_code": "311", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000L-3.68KTL", "type_code": "303", "mppt": 2, "string_mppt": "1", "p_dc": 5.5, "p_ac": 3.68},
    {"model": "SUN2000L-4KTL", "type_code": "302", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000L-4KTL-CN", "type_code": "308", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000L-4KTL-CN-4G", "type_code": "309", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000L-4.125KTL-JP", "type_code": "331", "mppt": 2, "string_mppt": "1", "p_dc": 6.2, "p_ac": 4.125},
    {"model": "SUN2000L-4.6KTL", "type_code": "301", "mppt": 2, "string_mppt": "1", "p_dc": 6.9, "p_ac": 4.6},
    {"model": "SUN2000L-4.95KTL-JP", "type_code": "330", "mppt": 2, "string_mppt": "1", "p_dc": 7.4, "p_ac": 4.95},
    {"model": "SUN2000L-5KTL", "type_code": "300", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000L-5KTL-CN", "type_code": "306", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000L-5KTL-CN-4G", "type_code": "307", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},

    # --- Dòng dân dụng / áp mái nhỏ 2KTL - 12KTL ---
    {"model": "SUN2000-2KTL-L0", "type_code": "338", "mppt": 2, "string_mppt": "1", "p_dc": 3.0, "p_ac": 2.0},
    {"model": "SUN2000-2KTL-L1", "type_code": "349", "mppt": 2, "string_mppt": "1", "p_dc": 3.0, "p_ac": 2.0},
    {"model": "SUN2000-3KTL-CNL0", "type_code": "334", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000-3KTL-L0", "type_code": "339", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000-3KTL-L1", "type_code": "348", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000-3KTL-M0", "type_code": "410", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000-3KTL-M1", "type_code": "424", "mppt": 2, "string_mppt": "1", "p_dc": 4.5, "p_ac": 3.0},
    {"model": "SUN2000-3.68KTL-L10", "type_code": "347", "mppt": 2, "string_mppt": "1", "p_dc": 5.5, "p_ac": 3.68},
    {"model": "SUN2000-3.8KTL-USL0", "type_code": "318,319", "mppt": 2, "string_mppt": "1", "p_dc": 5.7, "p_ac": 3.8},
    {"model": "SUN2000-4KTL-CNL0", "type_code": "335", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000-4KTL-L0", "type_code": "340", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000-4KTL-L1", "type_code": "346", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000-4KTL-M0", "type_code": "411", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000-4KTL-M1", "type_code": "425", "mppt": 2, "string_mppt": "1", "p_dc": 6.0, "p_ac": 4.0},
    {"model": "SUN2000-4.6KTL-L1", "type_code": "345", "mppt": 2, "string_mppt": "1", "p_dc": 6.9, "p_ac": 4.6},
    {"model": "SUN2000-4.95KTL-JPL0", "type_code": "342", "mppt": 2, "string_mppt": "1", "p_dc": 7.4, "p_ac": 4.95},
    {"model": "SUN2000-4.95KTL-JPL1", "type_code": "350", "mppt": 2, "string_mppt": "1", "p_dc": 7.4, "p_ac": 4.95},
    {"model": "SUN2000-4.95KTL-NHL2", "type_code": "351", "mppt": 2, "string_mppt": "1", "p_dc": 7.4, "p_ac": 4.95},
    {"model": "SUN2000-5KTL-CNL0", "type_code": "336", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000-5KTL-L0", "type_code": "341", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000-5KTL-L1", "type_code": "344", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000-5KTL-M0", "type_code": "400,401", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000-5KTL-M1", "type_code": "426", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000-5KTL-USL0", "type_code": "315,316", "mppt": 2, "string_mppt": "1", "p_dc": 7.5, "p_ac": 5.0},
    {"model": "SUN2000-6KTL-CNL0", "type_code": "337", "mppt": 2, "string_mppt": "1", "p_dc": 9.0, "p_ac": 6.0},
    {"model": "SUN2000-6KTL-L1", "type_code": "343", "mppt": 2, "string_mppt": "1", "p_dc": 9.0, "p_ac": 6.0},
    {"model": "SUN2000-6KTL-M0", "type_code": "402,403", "mppt": 2, "string_mppt": "1", "p_dc": 9.0, "p_ac": 6.0},
    {"model": "SUN2000-6KTL-M1", "type_code": "427", "mppt": 2, "string_mppt": "1", "p_dc": 9.0, "p_ac": 6.0},
    {"model": "SUN2000-7.6KTL-USL0", "type_code": "312,313", "mppt": 2, "string_mppt": "1", "p_dc": 11.4, "p_ac": 7.6},
    {"model": "SUN2000-8KTL", "type_code": "5,415", "mppt": 2, "string_mppt": "2", "p_dc": 10.4, "p_ac": 8.0},
    {"model": "SUN2000-8KTL-M0", "type_code": "404,405,418", "mppt": 2, "string_mppt": "1", "p_dc": 12.0, "p_ac": 8.0},
    {"model": "SUN2000-8KTL-M1", "type_code": "428", "mppt": 2, "string_mppt": "1", "p_dc": 12.0, "p_ac": 8.0},
    {"model": "SUN2000-8KTL-M2", "type_code": "430", "mppt": 2, "string_mppt": "1", "p_dc": 12.0, "p_ac": 8.0},
    {"model": "SUN2000-9KTL-USL0", "type_code": "324,325", "mppt": 2, "string_mppt": "1", "p_dc": 13.5, "p_ac": 9.0},
    {"model": "SUN2000-10KTL", "type_code": "4,416", "mppt": 2, "string_mppt": "2", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "SUN2000-10KTL-M0", "type_code": "406,407,419", "mppt": 2, "string_mppt": "2", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "SUN2000-10KTL-M1", "type_code": "429", "mppt": 2, "string_mppt": "2", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "SUN2000-10KTL-M2", "type_code": "431", "mppt": 2, "string_mppt": "2", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "SUN2000-10KTL-USL0", "type_code": "332,333", "mppt": 2, "string_mppt": "2", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "SUN2000-11.4KTL-USL0", "type_code": "321,322", "mppt": 2, "string_mppt": "2", "p_dc": 17.1, "p_ac": 11.4},
    {"model": "SUN2000-12KTL", "type_code": "3,417", "mppt": 2, "string_mppt": "2", "p_dc": 18.0, "p_ac": 12.0},
    {"model": "SUN2000-12KTL-M0", "type_code": "408,420", "mppt": 2, "string_mppt": "2", "p_dc": 18.0, "p_ac": 12.0},
    {"model": "SUN2000-12KTL-M1", "type_code": "463", "mppt": 2, "string_mppt": "2", "p_dc": 18.0, "p_ac": 12.0},
    {"model": "SUN2000-12KTL-M2", "type_code": "432", "mppt": 2, "string_mppt": "2", "p_dc": 18.0, "p_ac": 12.0},

    # --- Dòng thương mại 15KTL - 45KTL ---
    {"model": "SUN2000-15KTL", "type_code": "2", "mppt": 2, "string_mppt": "2", "p_dc": 22.5, "p_ac": 15.0},
    {"model": "SUN2000-15KTL-M0", "type_code": "412,421", "mppt": 2, "string_mppt": "2", "p_dc": 22.5, "p_ac": 15.0},
    {"model": "SUN2000-15KTL-M2", "type_code": "433", "mppt": 2, "string_mppt": "2", "p_dc": 22.5, "p_ac": 15.0},
    {"model": "SUN2000-15KTL-M3", "type_code": "436", "mppt": 4, "string_mppt": "2", "p_dc": 22.5, "p_ac": 15.0},
    {"model": "SUN2000-17KTL", "type_code": "1", "mppt": 3, "string_mppt": "2", "p_dc": 25.5, "p_ac": 17.0},
    {"model": "SUN2000-17KTL-M0", "type_code": "413,422", "mppt": 3, "string_mppt": "2", "p_dc": 25.5, "p_ac": 17.0},
    {"model": "SUN2000-17KTL-M2", "type_code": "434", "mppt": 3, "string_mppt": "2", "p_dc": 25.5, "p_ac": 17.0},
    {"model": "SUN2000-17KTL-M3", "type_code": "437", "mppt": 4, "string_mppt": "2", "p_dc": 25.5, "p_ac": 17.0},
    {"model": "SUN2000-20KTL", "type_code": "0", "mppt": 3, "string_mppt": "2", "p_dc": 30.0, "p_ac": 20.0},
    {"model": "SUN2000-20KTL-M0", "type_code": "414,423", "mppt": 3, "string_mppt": "2", "p_dc": 30.0, "p_ac": 20.0},
    {"model": "SUN2000-20KTL-M2", "type_code": "435", "mppt": 3, "string_mppt": "2", "p_dc": 30.0, "p_ac": 20.0},
    {"model": "SUN2000-20KTL-M3", "type_code": "438,457", "mppt": 4, "string_mppt": "2", "p_dc": 30.0, "p_ac": 20.0},
    {"model": "SUN2000-22KTL-US", "type_code": "25", "mppt": 3, "string_mppt": "2", "p_dc": 33.0, "p_ac": 22.0},
    {"model": "SUN2000-23KTL", "type_code": "17", "mppt": 3, "string_mppt": "2", "p_dc": 34.5, "p_ac": 23.0},
    {"model": "SUN2000-23KTL-M3", "type_code": "439", "mppt": 4, "string_mppt": "2", "p_dc": 34.5, "p_ac": 23.0},
    {"model": "SUN2000-24.5KTL", "type_code": "16", "mppt": 3, "string_mppt": "2", "p_dc": 36.75, "p_ac": 24.5},
    {"model": "SUN2000-24.5KTL-M3", "type_code": "440", "mppt": 4, "string_mppt": "2", "p_dc": 36.75, "p_ac": 24.5},
    {"model": "SUN2000-24.7KTL-JP", "type_code": "32", "mppt": 3, "string_mppt": "2", "p_dc": 37.0, "p_ac": 24.7},
    {"model": "SUN2000-25KTL-NAM3", "type_code": "441", "mppt": 4, "string_mppt": "2", "p_dc": 37.5, "p_ac": 25.0},
    {"model": "SUN2000-25KTL-US", "type_code": "21", "mppt": 3, "string_mppt": "2", "p_dc": 37.5, "p_ac": 25.0},
    {"model": "SUN2000-28KTL", "type_code": "18", "mppt": 3, "string_mppt": "2", "p_dc": 42.0, "p_ac": 28.0},
    {"model": "SUN2000-28KTL-M3", "type_code": "442", "mppt": 4, "string_mppt": "2", "p_dc": 42.0, "p_ac": 28.0},
    {"model": "SUN2000-29.9KTL", "type_code": "60", "mppt": 3, "string_mppt": "2", "p_dc": 35.0, "p_ac": 29.9},
    {"model": "SUN2000-29.9KTL-M3", "type_code": "443,458", "mppt": 4, "string_mppt": "2", "p_dc": 44.85, "p_ac": 29.9},
    {"model": "SUN2000-30KTL-A", "type_code": "23", "mppt": 3, "string_mppt": "2", "p_dc": 45.0, "p_ac": 30.0},
    {"model": "SUN2000-30KTL-M3", "type_code": "444,459,462", "mppt": 4, "string_mppt": "2", "p_dc": 45.0, "p_ac": 30.0},
    {"model": "SUN2000-30KTL-NAM3", "type_code": "450", "mppt": 4, "string_mppt": "2", "p_dc": 45.0, "p_ac": 30.0},
    {"model": "SUN2000-30KTL-US", "type_code": "22", "mppt": 4, "string_mppt": "2", "p_dc": 45.0, "p_ac": 30.0},
    {"model": "SUN2000-33KTL", "type_code": "19", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-A", "type_code": "43", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-E001", "type_code": "44", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-JP", "type_code": "28", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-NAM3", "type_code": "451", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-NH", "type_code": "468", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-NHM3", "type_code": "455", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-33KTL-US", "type_code": "36", "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-36KTL", "type_code": "27", "mppt": 4, "string_mppt": "2", "p_dc": 54.0, "p_ac": 36.0},
    {"model": "SUN2000-36KTL-M3", "type_code": "445,460", "mppt": 4, "string_mppt": "2", "p_dc": 54.0, "p_ac": 36.0},
    {"model": "SUN2000-36KTL-NAM3", "type_code": "452", "mppt": 4, "string_mppt": "2", "p_dc": 54.0, "p_ac": 36.0},
    {"model": "SUN2000-36KTL-US", "type_code": "37", "mppt": 4, "string_mppt": "2", "p_dc": 54.0, "p_ac": 36.0},
    {"model": "SUN2000-40KTL", "type_code": "20", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-40KTL-JP", "type_code": "29", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-40KTL-M3", "type_code": "446,461", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-40KTL-NAM3", "type_code": "453", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-40KTL-NH", "type_code": "469", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-40KTL-NHM3", "type_code": "456", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-40KTL-US", "type_code": "35", "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-42KTL", "type_code": "26", "mppt": 4, "string_mppt": "2", "p_dc": 63.0, "p_ac": 42.0},
    {"model": "SUN2000-42KTL-M3", "type_code": "447", "mppt": 4, "string_mppt": "2", "p_dc": 63.0, "p_ac": 42.0},
    {"model": "SUN2000-43KTL-IN-C1", "type_code": "31", "mppt": 4, "string_mppt": "2", "p_dc": 64.5, "p_ac": 43.0},
    {"model": "SUN2000-43KTL-INM3", "type_code": "454", "mppt": 4, "string_mppt": "2", "p_dc": 64.5, "p_ac": 43.0},
    {"model": "SUN2000-44KTL-M3", "type_code": "448", "mppt": 4, "string_mppt": "2", "p_dc": 66.0, "p_ac": 44.0},
    {"model": "SUN2000-45KTL-US-HV-D0", "type_code": "34", "mppt": 4, "string_mppt": "2", "p_dc": 67.5, "p_ac": 45.0},

    # --- Dòng thương mại & công nghiệp C&I 50KTL - 80KTL ---
    {"model": "SUN2000-50KTL", "type_code": "30", "mppt": 6, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-50KTL-C1", "type_code": "24", "mppt": 6, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-50KTL-JPM0", "type_code": "53", "mppt": 6, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-50KTL-JPM1", "type_code": "59", "mppt": 6, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-50KTL-M0", "type_code": "50", "mppt": 6, "string_mppt": "2", "p_dc": 65.0, "p_ac": 50.0},
    {"model": "SUN2000-50KTL-M3", "type_code": "449", "mppt": 4, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-55KTL-HV-D1", "type_code": "38", "mppt": 6, "string_mppt": "2", "p_dc": 66.0, "p_ac": 55.0},
    {"model": "SUN2000-55KTL-HV-D1-001", "type_code": "40", "mppt": 6, "string_mppt": "2", "p_dc": 66.0, "p_ac": 55.0},
    {"model": "SUN2000-55KTL-IN-HV-D1", "type_code": "39", "mppt": 6, "string_mppt": "2", "p_dc": 66.0, "p_ac": 55.0},
    {"model": "SUN2000-60KTL-HV-D1", "type_code": "33", "mppt": 6, "string_mppt": "2", "p_dc": 72.0, "p_ac": 60.0},
    {"model": "SUN2000-60KTL-HV-D1-001", "type_code": "41", "mppt": 6, "string_mppt": "2", "p_dc": 72.0, "p_ac": 60.0},
    {"model": "SUN2000-60KTL-M0", "type_code": "55", "mppt": 6, "string_mppt": "2", "p_dc": 78.0, "p_ac": 60.0},
    {"model": "SUN2000-60KTL", "type_code": "55", "mppt": 6, "string_mppt": "2", "p_dc": 72.0, "p_ac": 60.0},
    {"model": "SUN2000-63KTL-JPH0", "type_code": "76", "mppt": 6, "string_mppt": "2", "p_dc": 75.6, "p_ac": 63.0},
    {"model": "SUN2000-63KTL-JPM0", "type_code": "51", "mppt": 6, "string_mppt": "2", "p_dc": 75.6, "p_ac": 63.0},
    {"model": "SUN2000-65KTL-M0", "type_code": "46", "mppt": 6, "string_mppt": "2", "p_dc": 78.0, "p_ac": 65.0},
    {"model": "SUN2000-70KTL-C1", "type_code": "45", "mppt": 6, "string_mppt": "2", "p_dc": 84.0, "p_ac": 70.0},
    {"model": "SUN2000-70KTL-INM0", "type_code": "48", "mppt": 6, "string_mppt": "2", "p_dc": 84.0, "p_ac": 70.0},
    {"model": "SUN2000-75KTL-C1", "type_code": "56", "mppt": 6, "string_mppt": "2", "p_dc": 90.0, "p_ac": 75.0},

    # --- Dòng công nghiệp & Utility 90KTL - 500KTL (Table 1-1) ---
    {"model": "SUN2000-90KTL-H0", "type_code": "75", "mppt": 6, "string_mppt": "2", "p_dc": 108.0, "p_ac": 90.0},
    {"model": "SUN2000-90KTL-H1", "type_code": "73", "mppt": 6, "string_mppt": "2", "p_dc": 108.0, "p_ac": 90.0},
    {"model": "SUN2000-90KTL-H2", "type_code": "81", "mppt": 6, "string_mppt": "2", "p_dc": 108.0, "p_ac": 90.0},
    {"model": "SUN2000-95KTL-INH0", "type_code": "74", "mppt": 6, "string_mppt": "2", "p_dc": 114.0, "p_ac": 95.0},
    {"model": "SUN2000-95KTL-INH1", "type_code": "82", "mppt": 6, "string_mppt": "2", "p_dc": 114.0, "p_ac": 95.0},
    {"model": "SUN2000-100KTL-H0", "type_code": "72", "mppt": 6, "string_mppt": "2", "p_dc": 120.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-H1", "type_code": "71", "mppt": 6, "string_mppt": "2", "p_dc": 120.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-H2", "type_code": "78", "mppt": 6, "string_mppt": "2", "p_dc": 120.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-INM0", "type_code": "143", "mppt": 10, "string_mppt": "2", "p_dc": 150.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-M0", "type_code": "141", "mppt": 6, "string_mppt": "2", "p_dc": 120.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-M1", "type_code": "142", "mppt": 10, "string_mppt": "2", "p_dc": 150.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-USH0", "type_code": "70", "mppt": 6, "string_mppt": "2", "p_dc": 120.0, "p_ac": 100.0},
    {"model": "SUN2000-105KTL-H1", "type_code": "79", "mppt": 6, "string_mppt": "2", "p_dc": 157.5, "p_ac": 105.0},
    {"model": "SUN2000-110KTL-M0", "type_code": "144", "mppt": 10, "string_mppt": "2", "p_dc": 165.0, "p_ac": 110.0},
    {"model": "SUN2000-110KTL", "type_code": "144", "mppt": 10, "string_mppt": "2", "p_dc": 165.0, "p_ac": 110.0},
    {"model": "SUN2000-111KTL-NHM0", "type_code": "146", "mppt": 10, "string_mppt": "2", "p_dc": 166.5, "p_ac": 111.0},
    {"model": "SUN2000-125KTL-JPH0", "type_code": "110", "mppt": 6, "string_mppt": "2", "p_dc": 150.0, "p_ac": 125.0},
    {"model": "SUN2000-125KTL-M0", "type_code": "145", "mppt": 10, "string_mppt": "2", "p_dc": 150.0, "p_ac": 125.0},
    {"model": "SUN2000-168KTL-H1", "type_code": "103", "mppt": 9, "string_mppt": "2", "p_dc": 201.6, "p_ac": 168.0},
    {"model": "SUN2000-175KTL-H0", "type_code": "101", "mppt": 9, "string_mppt": "2", "p_dc": 210.0, "p_ac": 175.0},
    {"model": "SUN2000-185KTL-H1", "type_code": "104", "mppt": 9, "string_mppt": "2", "p_dc": 222.0, "p_ac": 185.0},
    {"model": "SUN2000-185KTL-INH0", "type_code": "102", "mppt": 9, "string_mppt": "2", "p_dc": 222.0, "p_ac": 185.0},
    {"model": "SUN2000-193KTL-H0", "type_code": "105", "mppt": 9, "string_mppt": "2", "p_dc": 231.6, "p_ac": 193.0},
    {"model": "SUN2000-196KTL-H0", "type_code": "106", "mppt": 9, "string_mppt": "2", "p_dc": 235.2, "p_ac": 196.0},
    {"model": "SUN2000-196KTL-H1", "type_code": "107", "mppt": 9, "string_mppt": "2", "p_dc": 235.2, "p_ac": 196.0},
    {"model": "SUN2000-196KTL-H3", "type_code": "111", "mppt": 9, "string_mppt": "2", "p_dc": 235.2, "p_ac": 196.0},
    {"model": "SUN2000-200KTL-H2", "type_code": "108", "mppt": 9, "string_mppt": "2", "p_dc": 240.0, "p_ac": 200.0},
    {"model": "SUN2000-215KTL-H0", "type_code": "109", "mppt": 9, "string_mppt": "2", "p_dc": 258.0, "p_ac": 215.0},
    {"model": "SUN8000-500KTL", "type_code": "9", "mppt": 1, "string_mppt": "20", "p_dc": 600.0, "p_ac": 500.0},

    # --- Các model đời mới / mở rộng ngoài PDF Issue 04 (2023-01-10) ---
    {"model": "SUN2000-25KTL-M5", "type_code": "475", "mppt": 2, "string_mppt": "2", "p_dc": 37.5, "p_ac": 25.0},
    {"model": "SUN2000-30KTL-M3-NH", "type_code": "466", "mppt": 4, "string_mppt": "2", "p_dc": 45.0, "p_ac": 30.0},
    {"model": "SUN2000-36KTL-M3-NH", "type_code": "467", "mppt": 4, "string_mppt": "2", "p_dc": 54.0, "p_ac": 36.0},
    {"model": "SUN2000-50KTL-M3-NH", "type_code": "465", "mppt": 4, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-115KTL-M2", "type_code": "149", "mppt": 10, "string_mppt": "2", "p_dc": 172.5, "p_ac": 115.0},
    {"model": "SUN2000-150K-MG0", "type_code": "202", "mppt": 7, "string_mppt": "3", "p_dc": 225.0, "p_ac": 150.0},
    {"model": "SUN2000-215KTL-H3", "type_code": "113", "mppt": 9, "string_mppt": "2", "p_dc": 258.0, "p_ac": 215.0},
    {"model": "SUN2000-300KTL-H0", "type_code": "131", "mppt": 6, "string_mppt": "4", "p_dc": 360.0, "p_ac": 300.0},
    {"model": "SUN2000-330KTL-H1", "type_code": "130", "mppt": 6, "string_mppt": "4", "p_dc": 396.0, "p_ac": 330.0},

    # --- Các model ngoài PDF chưa xác minh Model ID riêng (chỉ match theo chuỗi thanh ghi 30000) ---
    {"model": "SUN2000-33KTL-CN", "type_code": None, "mppt": 3, "string_mppt": "2", "p_dc": 42.9, "p_ac": 33.0},
    {"model": "SUN2000-40KTL-CN", "type_code": None, "mppt": 4, "string_mppt": "2", "p_dc": 60.0, "p_ac": 40.0},
    {"model": "SUN2000-43KTL-IN-M1", "type_code": None, "mppt": 4, "string_mppt": "2", "p_dc": 64.5, "p_ac": 43.0},
    {"model": "SUN2000-50KTL-CN", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-50KTL-ZHM3", "type_code": None, "mppt": 4, "string_mppt": "2", "p_dc": 75.0, "p_ac": 50.0},
    {"model": "SUN2000-63KTL-JP", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 75.6, "p_ac": 63.0},
    {"model": "SUN2000-70KTL-CN", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 84.0, "p_ac": 70.0},
    {"model": "SUN2000-70KTL-IN-M0", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 84.0, "p_ac": 70.0},
    {"model": "SUN2000-75KTL-M1", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 93.75, "p_ac": 75.0},
    {"model": "SUN2000-80KTL-C1", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 96.0, "p_ac": 80.0},
    {"model": "SUN2000-90KTL-M0", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 108.0, "p_ac": 90.0},
    {"model": "SUN2000-100KTL-M2", "type_code": None, "mppt": 10, "string_mppt": "2", "p_dc": 150.0, "p_ac": 100.0},
    {"model": "SUN2000-100KTL-INH0", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 120.0, "p_ac": 100.0},
    {"model": "SUN2000-110KTL-CN", "type_code": None, "mppt": 10, "string_mppt": "2", "p_dc": 132.0, "p_ac": 110.0},
    {"model": "SUN2000-125KTL-JP0", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 150.0, "p_ac": 125.0},
    {"model": "SUN2000-150KTL-JP0", "type_code": None, "mppt": 6, "string_mppt": "2", "p_dc": 180.0, "p_ac": 150.0},
    {"model": "SUN2000-168KTL-INH1", "type_code": None, "mppt": 9, "string_mppt": "2", "p_dc": 201.6, "p_ac": 168.0},
]


# ============================================================================
# 3. GOODWE INVERTER MODELS
# ============================================================================
GOODWE_MODEL = [
    {"model": "GW80KMT", "type_code": "0", "mppt": 4, "string_mppt": "4", "p_dc": 80.0, "p_ac": 80.0},
    {"model": "GW100K-GT", "type_code": "0", "mppt": 8, "string_mppt": "2", "p_dc": 100.0, "p_ac": 100.0},
    {"model": "GW150K-GT-G10", "type_code": "0", "mppt": 10, "string_mppt": "2", "p_dc": 150.0, "p_ac": 150.0},
]


# ============================================================================
# 4. SOLIS INVERTER MODELS
# ============================================================================
SOLIS_MODEL = [
    {"model": "110K", "type_code": "0", "mppt": 10, "string_mppt": "2", "p_dc": 110.0, "p_ac": 110.0},
    {"model": "S6_EH3P", "type_code": "0", "mppt": 4, "string_mppt": "1", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "S6_EH3P10K", "type_code": "0", "mppt": 4, "string_mppt": "1", "p_dc": 15.0, "p_ac": 10.0},
    {"model": "S6_EH3P99_9K10_NV_YD_H", "type_code": "0", "mppt": 10, "string_mppt": "1", "p_dc": 200.0, "p_ac": 99.9},
]


# ============================================================================
# 5. BRAND CATALOG LOOKUP & HELPERS
# ============================================================================
MODEL_CATALOG = {
    "sungrow": SUNGROW_MODEL,
    "huawei": HUAWEI_MODEL,
    "goodwe": GOODWE_MODEL,
    "solis": SOLIS_MODEL,
}


def get_models_by_brand(brand: str) -> list[dict]:
    """Trả về danh sách model tách biệt theo hãng (huawei, sungrow, goodwe, solis)."""
    if not brand:
        return []
    return MODEL_CATALOG.get(str(brand).strip().lower(), [])


def _parse_decimal_type_codes(type_code) -> set[int]:
    """Chuyển mã type_code dạng thập phân (có thể cách nhau bởi dấu phẩy) sang set[int]; bỏ qua hex ('0x...')."""
    if type_code is None or isinstance(type_code, bool):
        return set()
    if isinstance(type_code, int):
        return {type_code}
    codes = set()
    for part in str(type_code).split(","):
        s = part.strip()
        if not s or s.lower().startswith("0x"):
            continue
        try:
            codes.add(int(s))
        except ValueError:
            continue
    return codes


def parse_model_string_config(str_mppt, mppt_count: int):
    """Tính (strings_per_mppt, total_strings) từ trường string_mppt trong catalog model."""
    raw = str(str_mppt if str_mppt is not None else "1").strip()
    mppts = int(mppt_count or 1)
    if ";" in raw:
        total_strings = sum(int(x) for x in raw.split(";") if x.isdigit())
        return None, total_strings
    try:
        spm = int(raw)
        return spm, spm * mppts
    except ValueError:
        return 1, mppts


def resolve_huawei_model(model_name: str = None, type_code=None):
    """Tra cứu model Huawei trong HUAWEI_MODEL theo Model (30000) và Model ID (30070)."""
    clean_name = (model_name or "").strip()
    upper_name = clean_name.upper()
    compact_name = upper_name.replace(" ", "")
    target_ids = _parse_decimal_type_codes(type_code)

    # Chỉ tra cứu trong catalog Huawei riêng biệt; vẫn bỏ qua mã hex ('0x...') nếu có
    huawei_entries = [
        entry for entry in get_models_by_brand("huawei")
        if not str(entry.get("type_code") or "").strip().lower().startswith("0x")
    ]

    def _name_matches(entry: dict) -> bool:
        if not upper_name:
            return False
        entry_upper = str(entry.get("model", "")).strip().upper()
        return entry_upper == upper_name or entry_upper.replace(" ", "") == compact_name

    def _id_matches(entry: dict) -> bool:
        return bool(target_ids and (target_ids & _parse_decimal_type_codes(entry.get("type_code"))))

    # 1. Khớp đồng thời Model (30000) và Model ID (30070) để phân biệt mã dùng chung (vd: 55, 104)
    if upper_name and target_ids:
        both = next((m for m in huawei_entries if _name_matches(m) and _id_matches(m)), None)
        if both:
            return both

    # 2. Khớp theo tên Model (30000)
    if upper_name:
        by_name = next((m for m in huawei_entries if _name_matches(m)), None)
        if by_name:
            return by_name

    # 3. Khớp theo Model ID (30070 / type_code)
    if target_ids:
        by_id = next((m for m in huawei_entries if _id_matches(m)), None)
        if by_id:
            return by_id

    return None


def build_huawei_info_from_parsed(
    parsed: dict,
    slave_id: int,
    default_model: str,
    default_kw: float,
    default_mppt: int,
    default_strings: int,
) -> dict:
    """Chuẩn hóa dict read_info() cho driver Huawei, ưu tiên mapping thông số từ HUAWEI_MODEL."""
    from datetime import datetime

    raw_model = (parsed.get("model_name") or "").strip()
    type_code = parsed.get("type_code")
    matched = resolve_huawei_model(raw_model, type_code)

    raw_rate_dc = parsed.get("rate_dc_kwp")
    raw_rate_ac = parsed.get("rate_ac_kw")
    raw_strings = parsed.get("string_count")
    raw_mppts = parsed.get("mppt_count")

    rate_dc = float(raw_rate_dc) if raw_rate_dc is not None else default_kw
    rate_ac = float(raw_rate_ac) if raw_rate_ac is not None else default_kw
    total_strings = int(raw_strings) if raw_strings is not None else default_strings
    mppts = int(raw_mppts) if raw_mppts is not None else default_mppt
    spm = total_strings // mppts if mppts > 0 else 2
    model_name = raw_model or default_model
    capacity_kw = rate_ac

    if matched:
        model_name = matched["model"]
        mppts = int(matched.get("mppt", mppts))
        spm, calc_strings = parse_model_string_config(matched.get("string_mppt", "2"), mppts)
        if calc_strings > 0:
            total_strings = calc_strings
        if matched.get("p_dc") is not None:
            rate_dc = float(matched["p_dc"])
        if matched.get("p_ac") is not None:
            rate_ac = float(matched["p_ac"])
            capacity_kw = rate_ac

    return {
        "brand": "Huawei",
        "model": model_name,
        "type_code": type_code,
        "serial_number": parsed.get("serial_number", ""),
        "capacity_kw": capacity_kw,
        "mppt_count": mppts,
        "firmware_version": "1.0",
        "phase_count": 3,
        "strings_per_mppt": spm,
        "string_count": total_strings,
        "rate_dc_kwp": rate_dc,
        "rate_ac_kw": rate_ac,
        "is_active": True,
        "slave_id": slave_id,
        "usage_start_at": datetime.now().isoformat(),
        "usage_end_at": None,
        "replaced_by_id": None,
    }


def _parse_sungrow_type_codes(type_code) -> set[int]:
    """Chuyển mã type_code Sungrow (thập phân hoặc hex '0x2C06,0x2C05') sang set[int]."""
    if type_code is None or isinstance(type_code, bool):
        return set()
    if isinstance(type_code, int):
        return {type_code}

    codes = set()
    for part in str(type_code).split(","):
        token = part.strip()
        if not token:
            continue
        try:
            codes.add(int(token, 16) if token.lower().startswith("0x") else int(token, 10))
        except ValueError:
            continue
    return codes


def resolve_sungrow_model(type_code=None):
    """Tra cứu model Sungrow trong SUNGROW_MODEL theo type_code (thanh ghi 4999)."""
    target_ids = _parse_sungrow_type_codes(type_code)
    if not target_ids:
        return None
    for entry in get_models_by_brand("sungrow"):
        if target_ids & _parse_sungrow_type_codes(entry.get("type_code")):
            return entry
    return None


def build_sungrow_info_from_parsed(
    parsed: dict,
    slave_id: int,
    default_model: str = "SG110CX",
    default_kw: float = 110.0,
    default_mppt: int = 9,
    default_strings: int = 18,
) -> dict:
    """Chuẩn hóa dict read_info() cho driver Sungrow, ưu tiên mapping theo type_code từ SUNGROW_MODEL."""
    from datetime import datetime

    type_code = parsed.get("type_code")
    matched = resolve_sungrow_model(type_code)
    rated_kw = float(parsed.get("rated_power") or default_kw)

    model_name = default_model
    mppts = default_mppt
    spm = default_strings // default_mppt if default_mppt > 0 else 2
    total_strings = default_strings
    rate_dc = rated_kw
    rate_ac = rated_kw
    capacity_kw = rated_kw

    if matched:
        model_name = matched["model"]
        mppts = int(matched.get("mppt", mppts))
        spm, calc_strings = parse_model_string_config(matched.get("string_mppt", "2"), mppts)
        if calc_strings > 0:
            total_strings = calc_strings
        if matched.get("p_dc") is not None:
            rate_dc = float(matched["p_dc"])
        if matched.get("p_ac") is not None:
            rate_ac = float(matched["p_ac"])
            capacity_kw = rate_ac

    return {
        "brand": "Sungrow",
        "model": model_name,
        "type_code": type_code,
        "serial_number": parsed.get("serial_number", ""),
        "capacity_kw": capacity_kw,
        "mppt_count": mppts,
        "firmware_version": "1.0",
        "phase_count": 3,
        "strings_per_mppt": spm,
        "string_count": total_strings,
        "rate_dc_kwp": rate_dc,
        "rate_ac_kw": rate_ac,
        "is_active": True,
        "slave_id": slave_id,
        "usage_start_at": datetime.now().isoformat(),
        "usage_end_at": None,
        "replaced_by_id": None,
    }


RENAC_MODEL = [
    {"model": "NAC80K", "type_code": "0x32", "mppt": 4, "string_mppt": "1", "p_dc": 88.0, "p_ac": 80.0},
]
