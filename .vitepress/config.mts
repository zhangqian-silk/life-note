import { defineConfig } from 'vitepress'

const repository = 'https://github.com/zhangqian-silk/silk-hub'

export default defineConfig({
  title: 'Silk Hub',
  description: '旅行、生活、开发环境与兴趣学习的个人知识库',
  lang: 'zh-CN',
  base: '/silk-hub/',
  lastUpdated: true,
  srcExclude: [
    'README.md',
    'agent.md',
    'travel/_prompt.md',
    'docs/**/*.md',
    'launch/skills/**/*.md',
    'launch/config/**/*.md'
  ],
  head: [
    ['meta', { name: 'theme-color', content: '#3451b2' }],
    ['meta', { name: 'author', content: 'zhangqian-silk' }]
  ],
  markdown: {
    image: {
      lazyLoading: true
    }
  },
  themeConfig: {
    nav: [
      { text: '首页', link: '/' },
      { text: '旅行攻略', link: '/travel/青岛' },
      { text: '开发环境', link: '/launch/Bootstrap' },
      { text: '日常生活', link: '/daily/营养元素' },
      { text: '游戏娱乐', link: '/games/mahjong/牌效率' },
      { text: '实用网站', link: '/web' }
    ],
    sidebar: {
      '/travel/': [
        {
          text: '旅行攻略',
          items: [
            { text: '青岛', link: '/travel/青岛' },
            { text: '洛阳', link: '/travel/洛阳' },
            { text: '银川', link: '/travel/银川' },
            { text: '江西', link: '/travel/江西' },
            { text: '山西（上）', link: '/travel/山西（上）' },
            { text: '山西（下）', link: '/travel/山西（下）' },
            { text: '万宁', link: '/travel/万宁' },
            { text: '义乌与横店', link: '/travel/义乌&横店' },
            { text: '长江游轮', link: '/travel/长江' }
          ]
        }
      ],
      '/launch/': [
        {
          text: '通用与跨平台',
          items: [
            { text: '新机冷启动（人工直接复制）', link: '/launch/Bootstrap' },
            { text: '持久化环境配置（三端统一）', link: '/launch/Environment' },
            { text: 'Persona 服务部署（Hub / Node / Manager）', link: '/launch/Persona' },
            { text: 'AI CLI 与 Magpie 网关', link: '/launch/AI-CLI' },
            { text: 'Agent Skills 与工程规范', link: '/launch/Skills' },
            { text: 'Zsh 与终端外观', link: '/launch/Zsh' },
            { text: '代理软件与订阅配置', link: '/launch/Proxy' }
          ]
        },
        {
          text: 'Windows 专区',
          items: [
            { text: 'Windows 导航', link: '/launch/windows/' },
            { text: 'Windows 基础环境', link: '/launch/windows/Basic/Windows' },
            { text: 'PotPlayer', link: '/launch/windows/program/PotPlayer' }
          ]
        }
      ],
      '/daily/': [
        {
          text: '日常生活',
          items: [
            { text: '营养元素与补剂', link: '/daily/营养元素' }
          ]
        }
      ],
      '/games/': [
        {
          text: '麻将',
          items: [
            { text: '基础牌效与单张取舍', link: '/games/mahjong/牌效率' },
            { text: '复合牌型与进张图鉴', link: '/games/mahjong/复合牌型' },
            { text: '全局构筑与实战策略', link: '/games/mahjong/实战策略' }
          ]
        },
        {
          text: 'Steam',
          items: [
            { text: 'Steam 市场与挂刀', link: '/games/steam' }
          ]
        }
      ]
    },
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: {
            tokenize: (text) => text
              .toLowerCase()
              .match(/[\p{Script=Han}]|[\p{Letter}\p{Number}]+/gu) ?? []
          },
          searchOptions: {
            fuzzy: 0.2,
            prefix: true,
            boost: { title: 4, text: 2, titles: 1 }
          }
        },
        translations: {
          button: {
            buttonText: '搜索文档',
            buttonAriaLabel: '搜索文档'
          },
          modal: {
            displayDetails: '显示详细列表',
            resetButtonTitle: '清除查询条件',
            backButtonTitle: '关闭搜索',
            noResultsText: '无法找到相关结果',
            footer: {
              selectText: '选择',
              selectKeyAriaLabel: '回车',
              navigateText: '切换',
              navigateUpKeyAriaLabel: '向上',
              navigateDownKeyAriaLabel: '向下',
              closeText: '关闭',
              closeKeyAriaLabel: 'Esc'
            }
          }
        }
      }
    },
    socialLinks: [
      { icon: 'github', link: repository }
    ],
    editLink: {
      pattern: `${repository}/edit/master/:path`,
      text: '在 GitHub 上编辑此页'
    },
    lastUpdated: {
      text: '最后更新于',
      formatOptions: {
        dateStyle: 'medium'
      }
    },
    docFooter: {
      prev: '上一篇',
      next: '下一篇'
    },
    outline: {
      level: [2, 4],
      label: '本页目录'
    },
    returnToTopLabel: '返回顶部',
    sidebarMenuLabel: '目录',
    darkModeSwitchLabel: '主题',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    notFound: {
      title: '页面未找到',
      quote: '这里没有你要找的内容。',
      linkLabel: '返回首页',
      linkText: '返回首页'
    },
    footer: {
      message: '内容采用 MIT License 发布',
      copyright: 'Copyright © 2022-present Zhang Qian'
    }
  }
})
