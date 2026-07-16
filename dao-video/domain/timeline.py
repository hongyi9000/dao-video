"""Timeline — 时间轴定义"""
from dataclasses import dataclass, field


@dataclass
class TimelineEvent:
    """时间轴上的一个事件（字幕段、图层出现/消失等）。"""
    start: float = 0.0
    end: float = 0.0
    data: dict = field(default_factory=dict)


@dataclass
class Timeline:
    """渲染时间轴。"""
    events: list[TimelineEvent] = field(default_factory=list)
    total_duration: float = 0.0

    def add(self, start: float, end: float, **data):
        self.events.append(TimelineEvent(start=start, end=end, data=data))
