import QtQuick
import QtQuick.Layouts
import "../../"
import "../../reusables"

WallpaperTabState {
    id: wallpaperTabRoot

    property alias wpDirDropdown: wallpaperDirRow.wpDirDropdown
    property alias searchProviderDropdown: searchProviderRow.providerDropdown

    onVisibleChanged: {
        if (!visible && wpDirDropdown.isOpen) wpDirDropdown.closePopup();
        if (!visible && searchProviderDropdown.isOpen) searchProviderDropdown.closePopup();
    }

    GuideScrollView {
        rootObj: wallpaperTabRoot.rootObj

        WallpaperPreview { tab: wallpaperTabRoot }

        WallpaperDirRow { id: wallpaperDirRow; tab: wallpaperTabRoot }

        // Local: the Nikaos picker keeps its own search, styles and slideshow,
        // so these upstream rows stay hidden.
        WallpaperSearchProviderRow { id: searchProviderRow; tab: wallpaperTabRoot; visible: false }

        PickerStyleRow { tab: wallpaperTabRoot; visible: false }

        WallpaperCarouselSection { tab: wallpaperTabRoot; visible: false }

        TransitionModeRow { tab: wallpaperTabRoot }

        TransitionEffectsSection { tab: wallpaperTabRoot }

        VideoWallpaperSection { tab: wallpaperTabRoot }
    }
}
