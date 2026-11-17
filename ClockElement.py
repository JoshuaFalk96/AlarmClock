import qtawesome as qta
from PySide6.QtCore import Qt, QDateTime, QTimeZone, QTime, QDate, QObject
from PySide6.QtWidgets import QWidget, QGridLayout, QHBoxLayout, QToolButton, QMenu, QWidgetAction, QPushButton, \
    QDateTimeEdit, QVBoxLayout, QLabel, QComboBox, QStackedWidget, QLCDNumber, QFrame

colors = [
    'red',
    'green',
    'blue',
    'yellow',
    'black'
]


class EditAction(QWidgetAction):
    # parent class for timezone and alarm time edit menu items
    def _generate_layout(self, input_widget: QWidget):
        # create a dummy widget to hold layout
        edit_layout_container = QWidget()
        edit_layout = QHBoxLayout(edit_layout_container)
        edit_layout.setContentsMargins(25, 0, 20, 0)

        # setup button for confirming edit
        confirm_button = QPushButton('OK')
        confirm_button.setFixedWidth(30)

        # have the button trigger the action
        confirm_button.clicked.connect(lambda: self.trigger())

        # add input field and confirm button to layout of custom widget
        edit_layout.addWidget(input_widget)
        edit_layout.addWidget(confirm_button)

        # set dummy widget with the layout as default of this action
        self.setDefaultWidget(edit_layout_container)


class TimeEditAction(EditAction):
    # menu item for editing alarm time
    def __init__(self, parent: QObject, alarm_time: QTime):
        super().__init__(parent)
        # setup time input field of setting alarm time
        self._alarm_edit_time_input = QDateTimeEdit(alarm_time)
        self._alarm_edit_time_input.setDisplayFormat("HH:mm")

        # use function of parent class to add confirm button and add as default widget of action
        self._generate_layout(self._alarm_edit_time_input)

    def get_time(self) -> QTime:
        # provide time set in input field
        return self._alarm_edit_time_input.time()


class TimezoneEditAction(EditAction):
    # menu item for editing time zone
    def __init__(self, parent: QObject, /):
        super().__init__(parent)
        # setup dropdown field for the different timezones
        self._timezones_combo_box = QComboBox()
        # enable typing in field to search for timezone
        self._timezones_combo_box.setEditable(True)
        self._timezones_combo_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self._timezones_combo_box.activated.connect(lambda: self.trigger())

        # add all timezones the OS supports to the list
        for timezone_id in QTimeZone.availableTimeZoneIds():
            # get the timezone object
            timezone = QTimeZone(timezone_id)
            # get the localized name and add timezone id to differentiate same name in different region
            timezone_name = timezone.displayName(QTimeZone.TimeType.GenericTime) + ' (' + str(timezone_id)[2:-1] + ')'
            # add the timezone object represented by the localized name
            self._timezones_combo_box.addItem(timezone_name, timezone)

        # use function of parent class to add confirm button and set as default widget of action
        self._generate_layout(self._timezones_combo_box)

    def get_timezone(self) -> QTimeZone:
        return self._timezones_combo_box.currentData()


class ClockElement(QFrame):
    def __init__(self, is_analog: bool = True, is_am_pm: bool = False, is_alarm_set: bool = False,
                 alarm_time: QTime = QTime.currentTime(),
                 timezone: QTimeZone = QTimeZone.systemTimeZone(), *args, **kwargs):
        super().__init__(*args, **kwargs)
        # settings for this clock from parameter
        self._is_analog = is_analog  # default True
        self._is_am_pm = is_am_pm  # default False
        self._is_alarm_set = is_alarm_set  # default false
        self._alarm_time = alarm_time  # default local time at creation
        self._timezone = timezone  # default local timezone of machine

        self.setFrameStyle(self.Shape.StyledPanel)

        # TODO actual clock GUI
        clock_container = QWidget()
        clock_container.setMinimumSize(200, 200)
        clock_container_layout = QVBoxLayout(clock_container)
        clock_container_layout.setContentsMargins(0, 0, 0, 0)

        # create widget for analog clock
        analog_clock_widget = QWidget()
        analog_clock_layout = QVBoxLayout(analog_clock_widget)
        # add placeholder title
        analog_clock_layout.addWidget(QLabel('analog clock'))
        # display current time
        analog_clock_layout.addWidget(QLabel('current time'))
        # display alarm time
        self._analog_alarm_widget = QLabel('--:--')
        analog_clock_layout.addWidget(self._analog_alarm_widget)

        # create widget for digital clock
        digital_clock_widget = QWidget()
        digital_clock_layout = QVBoxLayout(digital_clock_widget)
        # display current time
        self._digital_time_widget = QLCDNumber(6)
        digital_clock_layout.addWidget(self._digital_time_widget)
        # display alarm time
        self._digital_alarm_widget = QLCDNumber(6)
        digital_clock_layout.addWidget(self._digital_alarm_widget)
        # stacked widget to show exclusively analog or digital clock
        self._clock_representation_widget = QStackedWidget()
        self._clock_representation_widget.currentChanged.connect(self._update_analog_clock)
        self._clock_representation_widget.currentChanged.connect(self._update_digital_clock)
        # add analog clock at index 0
        self._clock_representation_widget.addWidget(analog_clock_widget)
        # add digital clock at index 1
        self._clock_representation_widget.addWidget(digital_clock_widget)
        # set representation to analog or digital based on setting
        self._clock_representation_widget.setCurrentIndex(0 if self._is_analog else 1)

        # create label for displaying timezone
        self._timezone_label = QLabel()
        self._timezone_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # set displayed timezone based on setting
        self._set_timezone(self._timezone)

        # add clock widget to layout
        clock_container_layout.addWidget(self._clock_representation_widget)
        # add time zone label to layout below clock
        clock_container_layout.addWidget(self._timezone_label)

        # a container for the layout of the edit and delete buttons
        button_container = QWidget()
        button_container_layout = QHBoxLayout(button_container)
        button_container_layout.setContentsMargins(5, 5, 5, 5)
        button_container_layout.setSpacing(0)

        # edit button for opening settings menu
        edit_button = QToolButton()
        edit_button.setIcon(qta.icon('fa6s.pen'))
        edit_button.setPopupMode(edit_button.ToolButtonPopupMode.InstantPopup)
        self._edit_menu = QMenu(self)
        self._rebuild_edit_menu()
        edit_button.setMenu(self._edit_menu)
        edit_button.setStyleSheet("QToolButton::menu-indicator { image: none; }")

        # delete button for removing this clock permanently
        delete_button = QToolButton()
        delete_button.setIcon(qta.icon('fa6s.trash'))
        delete_button.clicked.connect(lambda: self.deleteLater())

        # adding buttons to the button layout with flexible spacer between them
        button_container_layout.addWidget(edit_button)
        button_container_layout.addStretch()
        button_container_layout.addWidget(delete_button)

        # define the layout for this entire widget
        top_layout = QGridLayout(self)
        top_layout.setContentsMargins(0, 0, 0, 0)
        # add the different layout container to the same cell to allow overlap
        top_layout.addWidget(clock_container, 0, 0)
        top_layout.addWidget(button_container, 0, 0, alignment=Qt.AlignmentFlag.AlignTop)

    def _rebuild_edit_menu(self):
        # clear the edit menu
        self._edit_menu.clear()

        # add options for choosing analog or digital representation
        self._edit_menu.addSection('display')
        if self._is_analog:
            # if the clock is analog, display option to turn digital
            self._edit_menu.addAction('set digital', self._set_digital)
        else:
            # if the clock is digital display option to turn analog
            self._edit_menu.addAction('set analog', self._set_analog)

            # only display am/pm or 24h choice when clock is digital
            if self._is_am_pm:
                # if clock is am/pm display option for 24h format
                self._edit_menu.addAction('set to 24h', self._set_24h)
            else:
                # if clock is 24h display option for am/pm format
                self._edit_menu.addAction('set to am/pm', self._set_am_pm)

        # add option for choosing the timezone
        self._edit_menu.addSection('timezone')
        timezone_edit_action = TimezoneEditAction(self._edit_menu)
        timezone_edit_action.triggered.connect(lambda: self._set_timezone(timezone_edit_action.get_timezone()))
        self._edit_menu.addAction(timezone_edit_action)

        # add options for alarm time
        self._edit_menu.addSection('alarm')
        # add custom widget action for choosing alarm time
        time_edit_action = TimeEditAction(self._edit_menu, self._alarm_time)
        time_edit_action.triggered.connect(lambda x: self._set_alarm_time(time_edit_action.get_time()))
        self._edit_menu.addAction(time_edit_action)

        # add option for turning on or off alarm function
        if self._is_alarm_set:
            # if alarm is on display option to turn alarm off
            self._edit_menu.addAction('turn off alarm', self._set_alarm_off)
        else:
            # if alarm is off display option to turn alarm on
            self._edit_menu.addAction('turn on alarm', self._set_alarm_on)

    def _update_digital_clock(self):
        if self._is_am_pm:
            current_time_string = QDateTime.currentDateTime(self._timezone).toString("hh:mmA")[:-1]
            alarm_time_string = self._alarm_time.toString("hh:mmA")[:-1]
        else:
            current_time_string = QDateTime.currentDateTime(self._timezone).toString("HH:mm")
            alarm_time_string = self._alarm_time.toString("HH:mm")
        self._digital_time_widget.display(current_time_string)
        self._digital_alarm_widget.display(alarm_time_string if self._is_alarm_set else '--:--')

    def _update_analog_clock(self):
        pass

    def _set_digital(self):
        self._is_analog = False
        # digital clock representation is at index 1
        self._clock_representation_widget.setCurrentIndex(1)
        self._rebuild_edit_menu()
        print('setting digital')

    def _set_analog(self):
        self._is_analog = True
        # analog clock representation is at index 1
        self._clock_representation_widget.setCurrentIndex(0)
        self._rebuild_edit_menu()
        print('setting analog')

    def _set_24h(self):
        self._is_am_pm = False
        self._update_digital_clock()
        self._rebuild_edit_menu()
        print('setting 24h')

    def _set_am_pm(self):
        self._is_am_pm = True
        self._update_digital_clock()
        self._rebuild_edit_menu()
        print('setting am/pm')

    def _set_alarm_on(self):
        self._is_alarm_set = True
        self._update_digital_clock()
        self._set_alarm_time(self._alarm_time)
        self._rebuild_edit_menu()
        print('turning alarm on')

    def _set_alarm_off(self):
        self._is_alarm_set = False
        self._update_digital_clock()
        self._analog_alarm_widget.setText('--:--')
        self._rebuild_edit_menu()
        print('turning alarm off')

    def _set_alarm_time(self, time: QTime):
        self._alarm_time = time
        self._update_digital_clock()
        set_time = QDateTime(QDate.currentDate(), self._alarm_time, self._timezone)
        self._analog_alarm_widget.setText('alarm time: ' + set_time.toString("hh:mm"))
        print('setting alarm time ' + set_time.toString("hh:mm"))

    def _set_timezone(self, timezone: QTimeZone):
        self._timezone = timezone
        self._update_digital_clock()
        self._update_analog_clock()
        self._timezone_label.setText(
            '<b>{0} ({1}</b>)'.format(self._timezone.displayName(QTimeZone.TimeType.GenericTime,
                                                                 QTimeZone.NameType.ShortName),
                                      self._timezone.displayName(QTimeZone.TimeType.GenericTime,
                                                                 QTimeZone.NameType.OffsetName)))

        print('setting timezone ' + self._timezone.displayName(QTimeZone.TimeType.GenericTime))
