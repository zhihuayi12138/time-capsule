import { AbilityConstant, ConfigurationConstant, UIAbility, Want } from '@kit.AbilityKit';
import { hilog } from '@kit.PerformanceAnalysisKit';
import { window } from '@kit.ArkUI';
import { AppCtx } from '../common/AppCtx';
import { DeepLink } from '../common/DeepLink';
import { CapsuleRepo } from '../data/CapsuleRepo';

const DOMAIN: number = 0x0000;
const TAG: string = 'TimeCapsule';

export default class EntryAbility extends UIAbility {
  onCreate(want: Want, launchParam: AbilityConstant.LaunchParam): void {
    try {
      this.context.getApplicationContext().setColorMode(ConfigurationConstant.ColorMode.COLOR_MODE_LIGHT);
    } catch (err) {
      hilog.error(DOMAIN, TAG, 'setColorMode failed: %{public}s', JSON.stringify(err));
    }
    // 数据层与媒体层都依赖 context，必须在这里就把全局上下文交出去，
    // 否则页面 aboutToAppear 里第一次读库会拿不到 filesDir。
    AppCtx.set(this.context);
    CapsuleRepo.init().then(() => {
      hilog.info(DOMAIN, TAG, 'CapsuleRepo ready');
    }).catch((err: Error) => {
      hilog.error(DOMAIN, TAG, 'CapsuleRepo init failed: %{public}s', err.message);
    });
    hilog.info(DOMAIN, TAG, 'Ability onCreate');
    // 冷启动时也可能是从提醒或卡片拉起来的，这里先把目标 id 存下来，
    // 页面 bootstrap 完再跳（页面不一定会立刻存在）。
    DeepLink.capture(want);
  }

  /**
   * 应用已在运行时被提醒或卡片拉起。
   * 少了这个回调，点通知只会把应用切到前台并停在原来的页面 ——
   * 之前就是这个缺陷：wantAgent 的 uri 根本没人解析。
   */
  onNewWant(want: Want, launchParam: AbilityConstant.LaunchParam): void {
    hilog.info(DOMAIN, TAG, 'Ability onNewWant');
    DeepLink.capture(want);
  }

  onDestroy(): void {
    hilog.info(DOMAIN, TAG, 'Ability onDestroy');
  }

  onWindowStageCreate(windowStage: window.WindowStage): void {
    hilog.info(DOMAIN, TAG, 'Ability onWindowStageCreate');

    windowStage.loadContent('pages/Index', (err) => {
      if (err.code) {
        hilog.error(DOMAIN, TAG, 'Failed to load the content. Cause: %{public}s', JSON.stringify(err));
        return;
      }
      hilog.info(DOMAIN, TAG, 'Succeeded in loading the content.');
    });
  }

  onWindowStageDestroy(): void {
    hilog.info(DOMAIN, TAG, 'Ability onWindowStageDestroy');
  }

  onForeground(): void {
    hilog.info(DOMAIN, TAG, 'Ability onForeground');
  }

  onBackground(): void {
    hilog.info(DOMAIN, TAG, 'Ability onBackground');
  }
}
