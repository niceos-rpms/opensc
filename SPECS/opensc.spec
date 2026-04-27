%global _unpackaged_files_terminate_build 1

Name:           opensc
Version:        0.26.1
Release:        1%{?dist}
Summary:        Smart card library and applications
Summary(ru):    Библиотека и утилиты для смарт-карт

License:        LGPL-2.1-or-later AND BSD-3-Clause
URL:            https://github.com/OpenSC/OpenSC/wiki
Source0:        https://github.com/OpenSC/OpenSC/releases/download/%{version}/%{name}-%{version}.tar.gz
Source1:        opensc.module

Packager:       NICE SOFT GROUP LLC (ООО "НАЙС СОФТ ГРУПП") 5024245440 <niceos@ncsgp.ru>
Vendor:         NiceSOFT
Distribution:   NiceOS.Core
BugURL:         https://bugs.niceos.ru/
VCS:            https://specs.niceos.ru/rmps/%{name}

Patch0001:      https://src.fedoraproject.org/rpms/opensc/raw/rawhide/f/opensc-0.19.0-pinpad.patch
Patch0008:      https://src.fedoraproject.org/rpms/opensc/raw/rawhide/f/opensc-0.22.0-file-cache.patch
Patch0009:      https://src.fedoraproject.org/rpms/opensc/raw/rawhide/f/opensc-0.26.1-compiler.patch
Patch0010:      https://src.fedoraproject.org/rpms/opensc/raw/rawhide/f/opensc-0.26.1-bash-completion.patch

BuildRequires:  autoconf
BuildRequires:  automake
BuildRequires:  gcc
BuildRequires:  libtool
BuildRequires:  make
BuildRequires:  pkgconfig

BuildRequires:  bash-completion
BuildRequires:  docbook-style-xsl
BuildRequires:  libcmocka-devel
BuildRequires:  openpace-devel
BuildRequires:  openssl
BuildRequires:  openssl-devel
BuildRequires:  pcsc-lite-devel
BuildRequires:  readline-devel
BuildRequires:  softhsm
BuildRequires:  vim-common
BuildRequires:  zlib-devel

BuildRequires:  /usr/bin/xsltproc

Requires:       %{name}-libs%{?_isa} = %{version}-%{release}
Requires:       pcsc-lite

Obsoletes:      coolkey <= 1.1.0-36
Obsoletes:      mozilla-opensc-signer < 0.12.0
Obsoletes:      opensc-devel < 0.12.0

# RU: В апстриме это бандлится.
# EN: Bundled in upstream sources.
Provides:       bundled(simclist) = 1.5

%description
OpenSC provides a set of libraries and utilities to work with smart cards. Its
main focus is on cards that support cryptographic operations and facilitate
their use in security applications such as authentication, mail encryption and
digital signatures. OpenSC implements the PKCS#11 API so applications
supporting this API can use it. On the card, OpenSC implements the PKCS#15
standard and aims to be compatible with every software/card that does so.

%description -l ru
OpenSC предоставляет библиотеки и утилиты для работы со смарт-картами, в первую
очередь поддерживающими криптографические операции. Пакет облегчает применение
смарт-карт в задачах безопасности (аутентификация, шифрование почты, цифровые
подписи). OpenSC реализует API PKCS#11, поэтому приложения, поддерживающие этот
API, могут использовать его. На карте реализуется стандарт PKCS#15.

%package        libs
Summary:        OpenSC shared libraries
Summary(ru):    Разделяемые библиотеки OpenSC
Requires:       pcsc-lite-libs%{?_isa}

%description -n %{name}-libs
Shared libraries for OpenSC.

%description -l ru -n %{name}-libs
Разделяемые библиотеки OpenSC.

%post -n %{name}-libs -p /sbin/ldconfig
%postun -n %{name}-libs -p /sbin/ldconfig

%prep
# RU: Явно отключаем авто-применение патчей, так как патчи применяются ниже вручную.
# EN: Explicitly disable auto-patching since patches are applied manually below.
%autosetup -N -p1

%patch -P 1  -p1 -b .pinpad
%patch -P 8  -p1 -b .file-cache
%patch -P 9  -p1 -b .compiler
%patch -P 10 -p1 -b .bash-completion

XFAIL_TESTS="test-pkcs11-tool-test-threads.sh test-pkcs11-tool-test.sh"

# RU: В FIPS OpenSSL не позволяет RSA-PKCS — тест ожидаемо падает.
# EN: In FIPS mode OpenSSL disallows RSA-PKCS — the test is expected to fail.
if [ -f "/proc/sys/crypto/fips_enabled" ] && [ "$(cat /proc/sys/crypto/fips_enabled)" = "1" ]; then
    XFAIL_TESTS="$XFAIL_TESTS test-pkcs11-tool-unwrap-wrap-test.sh"
fi

# RU: Подменяем XFAIL_TESTS в tests/Makefile.am (как в Fedora).
# EN: Replace XFAIL_TESTS in tests/Makefile.am (as done in Fedora).
sed -i -e "/XFAIL_TESTS/,\$ {
  s/XFAIL_TESTS.*/XFAIL_TESTS=$XFAIL_TESTS/
  q
}" tests/Makefile.am

cp -p src/pkcs15init/README ./README.pkcs15init
cp -p src/scconf/README.scconf .

# RU: Пример: путь без multilib-специфики.
# EN: Example: use a path without multilib specifics.
sed -i -e 's|/usr/local/towitoko/lib/|/usr/lib/ctapi/|' etc/opensc.conf.example.in

%build
autoreconf -fvi

# RU: lib64 rpaths (исправление в configure).
# EN: Fix lib64 rpaths in configure.
sed -i -e 's|"/lib /usr/lib\b|"/%{_lib} %{_libdir}|' configure || :

%set_build_flags
CFLAGS="%{optflags} -Wstrict-aliasing=2 -Wno-deprecated-declarations"

%configure \
    --disable-assert \
    --disable-autostart-items \
    --disable-notify \
    --disable-static \
    --enable-cmocka \
    --enable-pcsc \
    --enable-sm

%make_build

%check
# RU: Секция %check оставлена до %install как в исходнике, чтобы не менять порядок выполнения тестов.
# EN: The %check section is kept before %install as in the original to avoid changing test execution order.
%make_build check V=1

%install
%make_install

install -Dpm 0644 %{SOURCE1} %{buildroot}%{_datadir}/p11-kit/modules/opensc.module

# RU: Для обратной совместимости: ссылка на файл конфигурации арх-зависимым именем.
# EN: Backward compatibility: arch-specific config filename symlink.
ln -snf %{_sysconfdir}/opensc.conf %{buildroot}%{_sysconfdir}/opensc-%{_arch}.conf

find %{buildroot} -type f -name '*.la' -delete
rm -rf %{buildroot}%{_datadir}/doc/opensc

# RU: Убираем то, на что не должны линковаться.
# EN: Remove items that should not be linked against.
rm -f %{buildroot}%{_libdir}/libopensc.so
rm -f %{buildroot}%{_libdir}/pkgconfig/*.pc
rm -f %{buildroot}%{_libdir}/libsmm-local.so

# RU: pkcs11-register не нужен при использовании p11-kit.
# EN: pkcs11-register is not needed when using p11-kit.
rm -f %{buildroot}%{_bindir}/pkcs11-register
rm -f %{buildroot}%{_mandir}/man1/pkcs11-register.1*

# RU: Убираем notify-файлы.
# EN: Remove notify-related files.
rm -f %{buildroot}%{_datadir}/applications/org.opensc.notify.desktop
rm -f %{buildroot}%{_mandir}/man1/opensc-notify.1*


%files
%license COPYING
%doc NEWS README* README.pkcs15init README.scconf
%{_datadir}/bash-completion/*
%{_bindir}/cardos-tool
%{_bindir}/cryptoflex-tool
%{_bindir}/dnie-tool
%{_bindir}/dtrust-tool
%{_bindir}/egk-tool
%{_bindir}/eidenv
%{_bindir}/gids-tool
%{_bindir}/goid-tool
%{_bindir}/iasecc-tool
%{_bindir}/netkey-tool
%{_bindir}/npa-tool
%{_bindir}/openpgp-tool
%{_bindir}/opensc-asn1
%{_bindir}/opensc-explorer
%{_bindir}/opensc-tool
%{_bindir}/piv-tool
%{_bindir}/pkcs11-tool
%{_bindir}/pkcs15-crypt
%{_bindir}/pkcs15-init
%{_bindir}/pkcs15-tool
%{_bindir}/sc-hsm-tool
%{_bindir}/westcos-tool
%{_datadir}/opensc/

%files -n %{name}-libs
%config(noreplace) %{_sysconfdir}/opensc.conf
%config(noreplace) %{_sysconfdir}/opensc-%{_arch}.conf
%dir %{_datadir}/p11-kit
%dir %{_datadir}/p11-kit/modules
%{_datadir}/p11-kit/modules/opensc.module
%attr(0755,root,root) %{_libdir}/lib*.so.*
%{_libdir}/opensc-pkcs11.so
%{_libdir}/pkcs11-spy.so
%{_libdir}/onepin-opensc-pkcs11.so
%dir %{_libdir}/pkcs11
%{_libdir}/pkcs11/opensc-pkcs11.so
%{_libdir}/pkcs11/onepin-opensc-pkcs11.so
%{_libdir}/pkcs11/pkcs11-spy.so
%config(noreplace) %{_sysconfdir}/eac/cvc/DESCHSMCVCA00001
%config(noreplace) %{_sysconfdir}/eac/cvc/DESRCACC100001

%changelog
* Mon Jan 12 2026 NiceOS Team <niceos@ncsgp.ru> - 0.26.1-1
- Initial build for NiceOS (Первая сборка для НАЙС.ОС)
