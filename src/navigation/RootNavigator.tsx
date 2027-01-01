import React, { useEffect } from "react";
import { BackHandler, View } from "react-native";
import { useTheme } from "@/theme/ThemeContext";
import { markBackNavigation } from "@/navigation/navigationBack";
import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { useSession } from "@/services/session";
import { FloatingTabBar } from "@/components/FloatingTabBar";
import { LoginScreen } from "@/screens/auth/LoginScreen";
import { CompanyCodeScreen } from "@/screens/auth/CompanyCodeScreen";
import { useTenant } from "@/services/tenant";
import { HomeScreen } from "@/screens/home/HomeScreen";
import { ClockScreen } from "@/screens/attendance/ClockScreen";
import { AttendanceHistoryScreen } from "@/screens/attendance/AttendanceHistoryScreen";
import { AttendanceCorrectionHistoryScreen } from "@/screens/attendance/AttendanceCorrectionHistoryScreen";
import { LeaveListScreen } from "@/screens/leave/LeaveListScreen";
import { LeaveRequestScreen } from "@/screens/leave/LeaveRequestScreen";
import { AppraisalFeedbackScreen } from "@/screens/appraisal/AppraisalFeedbackScreen";
import { EmployeeDocumentDetailScreen } from "@/screens/documents/EmployeeDocumentDetailScreen";
import { ProfileChangeReviewScreen } from "@/screens/profile/ProfileChangeReviewScreen";
import { ProfileChangeReviewDetailScreen } from "@/screens/profile/ProfileChangeReviewDetailScreen";
import { AnnouncementsScreen } from "@/screens/announcements/AnnouncementsScreen";
import { OfflineReviewScreen } from "@/screens/attendance/OfflineReviewScreen";
import { DocumentReviewScreen } from "@/screens/documents/DocumentReviewScreen";
import { FaceReviewScreen } from "@/screens/profile/FaceReviewScreen";
import { DocumentReviewDetailScreen } from "@/screens/documents/DocumentReviewDetailScreen";
import { LeaveApprovalScreen } from "@/screens/leave/LeaveApprovalScreen";
import { OvertimeScreen } from "@/screens/leave/OvertimeScreen";
import { PayslipListScreen } from "@/screens/payroll/PayslipListScreen";
import { ProfileScreen } from "@/screens/profile/ProfileScreen";
import { AttendanceCorrectionScreen } from "@/screens/attendance/AttendanceCorrectionScreen";
import { NavBar } from "@/components/NavBar";
import { NotificationScreen } from "@/screens/notifications/NotificationScreen";
import { TaxScreen } from "@/screens/payroll/TaxScreen";
import { AppraisalScreen } from "@/screens/appraisal/AppraisalScreen";
import { StaffListScreen } from "@/screens/staff/StaffListScreen";
import { StaffDetailScreen } from "@/screens/staff/StaffDetailScreen";
import { StaffAttendanceScreen } from "@/screens/staff/StaffAttendanceScreen";
import { StaffHistoryScreen } from "@/screens/staff/StaffHistoryScreen";
import { FaceEnrollScreen } from "@/screens/profile/FaceEnrollScreen";
import { ProfilePhotoScreen } from "@/screens/profile/ProfilePhotoScreen";
import { ProfileDataScreen } from "@/screens/profile/ProfileDataScreen";
import { ProfileEditScreen } from "@/screens/profile/ProfileEditScreen";
import { ProfileDocsScreen } from "@/screens/profile/ProfileDocsScreen";
import { ProfileUploadScreen } from "@/screens/profile/ProfileUploadScreen";
import { ProfileSecurityScreen } from "@/screens/profile/ProfileSecurityScreen";
import { ProfilePasswordScreen } from "@/screens/profile/ProfilePasswordScreen";
import { RevealScope } from "@/components/Reveal";
import { MenuGuard } from "@/components/MenuGuard";
import { TourOverlay } from "@/components/Tour";
import { HrServiceScreen } from "@/screens/hr/HrServiceScreen";
import { TutorialScreen } from "@/screens/profile/TutorialScreen";
import { navigationRef } from "@/navigation/navigationRef";

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

// Pindah halaman seperti video referensi: tanpa geser, halaman lama langsung
// hilang, lalu isi halaman baru memudar masuk bergiliran (lihat Reveal.tsx).
const revealLayout = ({
  children,
  route,
}: {
  children: React.ReactElement;
  route: { key: string; name: string; params?: object };
}) => (
  <RevealScope routeKey={route.key}>
    <MenuGuard route={route}>{children}</MenuGuard>
  </RevealScope>
);

// Stack kecil di dalam tab Absensi (Clock -> History) dan tab Cuti
// (List -> Request) supaya tetap 1 tab tapi bisa navigasi berjenjang.
function AttendanceStack() {
  return (
    <Stack.Navigator
      screenLayout={revealLayout}
      screenOptions={{
        animation: "none",
        header: (props) => (
          <NavBar
            title={props.options.title ?? props.route.name}
            onBack={props.back ? props.navigation.goBack : undefined}
          />
        ),
      }}
    >
      <Stack.Screen
        name="Clock"
        component={ClockScreen}
        options={{ title: "Absensi", headerShown: false }}
      />
      <Stack.Screen
        name="History"
        component={AttendanceHistoryScreen}
        options={{ title: "Riwayat Absensi", headerShown: false }}
      />
      <Stack.Screen
        name="AttendanceCorrection"
        component={AttendanceCorrectionScreen}
        options={{ title: "Koreksi Absensi", headerShown: false }}
      />
      <Stack.Screen
        name="AttendanceCorrectionHistory"
        component={AttendanceCorrectionHistoryScreen}
        options={{ title: "Riwayat Koreksi", headerShown: false }}
      />
    </Stack.Navigator>
  );
}

function LeaveStack() {
  return (
    <Stack.Navigator
      screenLayout={revealLayout}
      screenOptions={{
        animation: "none",
        header: (props) => (
          <NavBar
            title={props.options.title ?? props.route.name}
            onBack={props.back ? props.navigation.goBack : undefined}
          />
        ),
      }}
    >
      <Stack.Screen
        name="LeaveList"
        component={LeaveListScreen}
        options={{ title: "Cuti & Pengajuan", headerShown: false }}
      />

      <Stack.Screen
        name="Overtime"
        component={OvertimeScreen}
        options={{ title: "Lembur", headerShown: false }}
      />

      <Stack.Screen
        name="LeaveRequest"
        component={LeaveRequestScreen}
        options={{ title: "Ajukan", headerShown: false }}
      />
    </Stack.Navigator>
  );
}

function PayrollStack() {
  return (
    <Stack.Navigator
      screenLayout={revealLayout}
      screenOptions={{
        animation: "none",
        header: (props) => (
          <NavBar
            title={props.options.title ?? props.route.name}
            onBack={props.back ? props.navigation.goBack : undefined}
          />
        ),
      }}
    >
      <Stack.Screen
        name="PayslipList"
        component={PayslipListScreen}
        options={{ title: "Slip Gaji", headerShown: false }}
      />
      <Stack.Screen
        name="TaxDetail"
        component={TaxScreen}
        options={{ title: "PPh 21 & BPJS", headerShown: false }}
      />
    </Stack.Navigator>
  );
}

function HomeStack({ initial = "HomeMain" }: { initial?: string } = {}) {
  return (
    <Stack.Navigator
      initialRouteName={initial}
      screenLayout={revealLayout}
      screenOptions={{ headerShown: false, animation: "none" }}
    >
      <Stack.Screen name="HomeMain" component={HomeScreen} />
      <Stack.Screen name="Announcements" component={AnnouncementsScreen} />
      <Stack.Screen name="OfflineReview" component={OfflineReviewScreen} />
      {/* Tujuan Aksi Cepat Beranda ikut ditumpuk di sini (nama sama dengan di
          tab asalnya), supaya geser/tombol kembali selalu pulang ke Beranda. */}
      <Stack.Screen name="Approval" component={LeaveApprovalScreen} />
      <Stack.Screen name="LeaveList" component={LeaveListScreen} />
      <Stack.Screen name="LeaveRequest" component={LeaveRequestScreen} />
      <Stack.Screen name="Overtime" component={OvertimeScreen} />
      <Stack.Screen name="Clock" component={ClockScreen} />
      <Stack.Screen name="History" component={AttendanceHistoryScreen} />
      <Stack.Screen
        name="AttendanceCorrection"
        component={AttendanceCorrectionScreen}
      />
      <Stack.Screen
        name="AttendanceCorrectionHistory"
        component={AttendanceCorrectionHistoryScreen}
      />
      <Stack.Screen name="PayslipList" component={PayslipListScreen} />
      <Stack.Screen name="TaxDetail" component={TaxScreen} />
      <Stack.Screen name="Notifications" component={NotificationScreen} />
      <Stack.Screen name="Appraisal" component={AppraisalScreen} />
      <Stack.Screen name="HrService" component={HrServiceScreen} />
      <Stack.Screen name="StaffList" component={StaffListScreen} />
      <Stack.Screen name="StaffDetail" component={StaffDetailScreen} />
      <Stack.Screen name="StaffAttendance" component={StaffAttendanceScreen} />
      <Stack.Screen name="StaffHistory" component={StaffHistoryScreen} />
      <Stack.Screen
        name="AppraisalFeedback"
        component={AppraisalFeedbackScreen}
      />
      <Stack.Screen name="DocumentReview" component={DocumentReviewScreen} />
      <Stack.Screen name="FaceReview" component={FaceReviewScreen} />
      <Stack.Screen
        name="ProfileChangeReview"
        component={ProfileChangeReviewScreen}
      />
      <Stack.Screen
        name="ProfileChangeReviewDetail"
        component={ProfileChangeReviewDetailScreen}
      />
      <Stack.Screen
        name="DocumentReviewDetail"
        component={DocumentReviewDetailScreen}
      />
    </Stack.Navigator>
  );
}

// Tab Notifikasi memakai kumpulan layar yang sama dengan Beranda (tujuan ketuk
// notifikasi ada di sana), hanya layar awalnya yang beda.
function NotificationStack() {
  return <HomeStack initial="Notifications" />;
}

function ProfileStack() {
  return (
    <Stack.Navigator
      screenLayout={revealLayout}
      screenOptions={{ headerShown: false, animation: "none" }}
    >
      <Stack.Screen name="ProfileMain" component={ProfileScreen} />
      <Stack.Screen name="ProfileData" component={ProfileDataScreen} />
      <Stack.Screen name="ProfileEdit" component={ProfileEditScreen} />
      <Stack.Screen name="ProfileDocs" component={ProfileDocsScreen} />
      <Stack.Screen name="FaceEnroll" component={FaceEnrollScreen} />
      <Stack.Screen name="ProfilePhoto" component={ProfilePhotoScreen} />
      <Stack.Screen name="ProfileUpload" component={ProfileUploadScreen} />
      <Stack.Screen
        name="EmployeeDocumentDetail"
        component={EmployeeDocumentDetailScreen}
      />
      <Stack.Screen name="ProfileSecurity" component={ProfileSecurityScreen} />
      <Stack.Screen name="ProfilePassword" component={ProfilePasswordScreen} />
      <Stack.Screen name="Tutorial" component={TutorialScreen} />
    </Stack.Navigator>
  );
}

function MainTabs() {
  const { employee } = useSession();
  const canApprove = employee?.role === "mss" || employee?.role === "hr";

  return (
    <View style={{ flex: 1 }}>
      <Tab.Navigator tabBar={(props) => <FloatingTabBar {...props} />}>
        <Tab.Screen
          name="Beranda"
          component={HomeStack}
          // Kembali ke tab Beranda selalu mendarat di akarnya, bukan di halaman yang tertinggal.
          options={{ headerShown: false, popToTopOnBlur: true }}
        />
        <Tab.Screen
          name="Absensi"
          component={AttendanceStack}
          options={{ headerShown: false }}
        />
        <Tab.Screen
          name="Notifikasi"
          component={NotificationStack}
          options={{ headerShown: false }}
        />
        {employee?.role === "hr" && (
          <Tab.Screen
            name="AbsensiTim"
            layout={revealLayout}
            component={StaffAttendanceScreen}
            options={{ headerShown: false }}
          />
        )}
        <Tab.Screen
          name="Cuti"
          component={LeaveStack}
          options={{ headerShown: false }}
        />
        {canApprove && (
          <Tab.Screen
            name="Approval"
            layout={revealLayout}
            component={LeaveApprovalScreen}
            options={{ headerShown: false }}
          />
        )}
        <Tab.Screen
          name="Slip Gaji"
          component={PayrollStack}
          options={{ headerShown: false }}
        />
        <Tab.Screen
          name="Profil"
          component={ProfileStack}
          options={{ headerShown: false }}
        />
      </Tab.Navigator>
      <TourOverlay />
    </View>
  );
}

export function RootNavigator() {
  const { employee, isReady: isSessionReady } = useSession();
  const { tenant, langganan, isReady: isTenantReady } = useTenant();
  const isReady = isSessionReady && isTenantReady;
  const c = useTheme();

  // Tombol kembali Android (fisik/gestur sistem) tidak lewat `kembali()`, sehingga halaman tujuan tidak memutar animasi
  // masuknya dan terasa kasar. Tandai dulu, lalu biarkan penanganan bawaan melakukan kembali.
  // Pendengar BackHandler dipanggil dari yang TERAKHIR didaftarkan, dan NavigationContainer
  // baru terpasang setelah `siap`; jadi pendengar ini harus didaftarkan sesudahnya (bukan saat
  // mount pertama), kalau tidak penanganan bawaan jalan lebih dulu dan tanda tidak pernah terpasang.
  useEffect(() => {
    if (!isReady) return;
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      markBackNavigation();
      return false;
    });
    return () => sub.remove();
  }, [isReady]);

  // Sesi tersimpan masih dipulihkan: tampilkan layar berlatar tema (bukan kosong/gelap) sebentar.
  if (!isReady) {
    return <View style={{ flex: 1, backgroundColor: c.bg }} />;
  }

  return (
    <NavigationContainer ref={navigationRef}>
      {/* Kode company dulu, lalu login; langganan berakhir mengunci seluruh aplikasi. */}
      {!tenant ? (
        <RevealScope>
          <CompanyCodeScreen />
        </RevealScope>
      ) : langganan && !langganan.aktif ? (
        <RevealScope>
          <CompanyCodeScreen isExpired />
        </RevealScope>
      ) : employee ? (
        <MainTabs />
      ) : (
        <RevealScope>
          <LoginScreen />
        </RevealScope>
      )}
    </NavigationContainer>
  );
}
